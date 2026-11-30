#pragma once
#include <atomic>
#include <chrono>
#include <deque>
#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <thread>

inline long long steady_ms() {
    return std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}

// The control thread never performs sink I/O. Both channels have independent,
// bounded queues. Only the writer owns its stream, outside the queue lock.
// Process shutdown uses _Exit after a bounded drain; blocked sink threads are
// then released by the OS. This is bounded-memory best effort, not hard RT.
class AsyncOutput {
    struct Item { std::string text; bool critical; };
    struct State {
        std::mutex mutex;
        std::deque<Item> queue;
        std::atomic<bool> writing{false}, failed{false}, critical_loss{false};
        std::atomic<unsigned long long> dropped{0};
        std::atomic<long long> progress{steady_ms()};
    };
    std::shared_ptr<State> state = std::make_shared<State>();
public:
    explicit AsyncOutput(std::function<bool(const std::string&)> sink) {
        auto shared = state;
        std::thread([shared, sink = std::move(sink)]() {
            while (true) {
                Item item;
                bool have = false;
                {
                    std::lock_guard<std::mutex> lock(shared->mutex);
                    if (!shared->queue.empty()) {
                        item = std::move(shared->queue.front()); shared->queue.pop_front();
                        shared->writing = true; have = true;
                    }
                }
                if (!have) { std::this_thread::sleep_for(std::chrono::milliseconds(2)); continue; }
                if (!sink(item.text)) { shared->failed = true; shared->writing = false; return; }
                shared->progress = steady_ms(); shared->writing = false;
            }
        }).detach();
    }
    void enqueue(std::string text, bool critical) {
        std::lock_guard<std::mutex> lock(state->mutex);
        if (state->failed) { ++state->dropped; return; }
        if (state->queue.empty() && !state->writing) state->progress = steady_ms();
        if (state->queue.size() >= 256) {
            auto replace = state->queue.begin();
            while (replace != state->queue.end() && replace->critical) ++replace;
            if (replace != state->queue.end()) state->queue.erase(replace);
            else if (!critical) { ++state->dropped; return; }
            else { state->queue.pop_front(); state->critical_loss = true; }
            ++state->dropped;
        }
        state->queue.push_back({std::move(text), critical});
    }
    bool idle() {
        std::lock_guard<std::mutex> lock(state->mutex);
        return state->queue.empty() && !state->writing;
    }
    bool unhealthy() {
        std::lock_guard<std::mutex> lock(state->mutex);
        return state->failed || state->critical_loss ||
            ((!state->queue.empty() || state->writing) && steady_ms() - state->progress > 1000);
    }
    unsigned long long dropped() const { return state->dropped; }
};
