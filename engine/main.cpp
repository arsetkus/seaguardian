#include <chrono>
#include <cmath>
#include <cstdlib>
#include <deque>
#include <fstream>
#include <iostream>
#include <mutex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <csignal>
#include "async_output.hpp"

using Millis = long long;
struct Engine {
    std::string state = "STARTUP", reason = "manual_arm_required";
    Millis heartbeat = -1, telemetry = -1, recovery = -1;
    unsigned long long sequence = 0;
    unsigned long long input_sequence = 0;
    bool emergency = false, acknowledged = false, sensor_valid = false;
    bool runtime_fault = false, transport_connected = true;
    double speed = 0, lat = 0, lon = 0;
    unsigned rejected = 0;
    std::string token;
    explicit Engine(std::string secret) : token(std::move(secret)) {}
    bool presence(Millis now) const { return heartbeat >= 0 && now - heartbeat < 3000; }
    bool sensors(Millis now) const { return sensor_valid && telemetry >= 0 && now - telemetry < 3000; }
    void set(const std::string& next, const std::string& why) { state = next; reason = why; }
    void trip(const std::string& why) {
        emergency = true; acknowledged = false;
        set("EMERGENCY", why);
    }
    void tick(Millis now) {
        if (state == "STARTUP" || (emergency && state != "RECOVERY")) return;
        if (state == "RECOVERY") {
            if (runtime_fault || !presence(now) || !sensors(now) || speed > 0.5) { trip(runtime_fault ? "runtime_io_fault" : "recovery_conditions_lost"); return; }
            if (now - recovery >= 1000) {
                emergency = false; acknowledged = false; set("NORMAL", "recovery_complete");
            }
            return;
        }
        if (heartbeat < 0 || now - heartbeat >= 6000) { trip("operator_presence_timeout"); return; }
        if (!sensors(now)) { set("SENSOR_FAULT", "telemetry_invalid_or_stale"); return; }
        if (!presence(now)) { set("WARNING", "operator_presence_delayed"); return; }
        set("NORMAL", "inputs_healthy");
    }
    bool event(const std::string& line, Millis now) {
        input_sequence = 0;
        auto reject = [&]() { ++rejected; return false; };
        if (line.size() > 256) return reject();
        std::istringstream input(line);
        int version; unsigned long long seq;
        std::string seq_text, kind, extra;
        if (!(input >> version >> seq_text >> kind) || version != 1 || seq_text.empty() ||
            seq_text.find_first_not_of("0123456789") != std::string::npos) return reject();
        try { seq = std::stoull(seq_text); } catch (...) { return reject(); }
        input_sequence = seq;
        if (seq <= sequence) return reject();
        double a = 0, b = 0, c = 0; int age = 0; std::string secret;
        if (kind == "HB") {
            if (!(input >> age) || age < 0 || age > 1000) return reject();
        } else if (kind == "TEL") {
            if (!(input >> a >> b >> c >> age) || !std::isfinite(a) || !std::isfinite(b) ||
                !std::isfinite(c) || a < 0 || a > 80 || std::abs(b) > 90 || std::abs(c) > 180 ||
                age < 0 || age > 1000) {
                sensor_valid = false; tick(now); return reject();
            }
        } else if (kind == "ARM" || kind == "RECOVER") {
            if (!(input >> secret) || secret != token || token.empty()) return reject();
        } else if (kind != "SOS" && kind != "ACK" && kind != "FAULT") return reject();
        if (input >> extra) return reject();
        // Consume a valid envelope even when its requested action is denied.
        sequence = seq;
        if (kind == "HB") heartbeat = now - age;
        else if (kind == "TEL") { speed = a; lat = b; lon = c; telemetry = now - age; sensor_valid = true; }
        else if (kind == "FAULT") sensor_valid = false;
        else if (kind == "SOS") trip("manual_sos");
        else if (kind == "ACK") {
            if (!emergency || state != "EMERGENCY" || runtime_fault) return reject();
            acknowledged = true; set("SAFE_STATE", "simulated_output_confirmed");
        } else if (kind == "ARM") {
            if (state != "STARTUP" || runtime_fault || !presence(now) || !sensors(now) || speed > 0.5) return reject();
            set("NORMAL", "operator_armed");
        } else if (kind == "RECOVER") {
            if (state != "SAFE_STATE" || runtime_fault || !acknowledged || !presence(now) || !sensors(now) || speed > 0.5) return reject();
            recovery = now; set("RECOVERY", "authorized_recovery");
        }
        tick(now); return true;
    }
    std::string json(Millis now) const {
        std::ostringstream o;
        o << "{\"uptime_ms\":" << now << ",\"state\":\"" << state << "\",\"reason\":\"" << reason
          << "\",\"emergency\":" << (emergency ? "true" : "false")
          << ",\"output\":\"" << (emergency ? acknowledged ? "CONFIRMED" : "REQUESTED" : "IDLE")
          << "\",\"presence_ok\":" << (presence(now) ? "true" : "false")
          << ",\"sensor_ok\":" << (sensors(now) ? "true" : "false")
          << ",\"speed\":" << speed << ",\"lat\":" << lat << ",\"lon\":" << lon
          << ",\"sequence\":" << sequence << ",\"event_sequence\":" << input_sequence << ",\"rejected\":" << rejected
          << ",\"runtime_fault\":" << (runtime_fault ? "true" : "false")
          << ",\"transport_connected\":" << (transport_connected ? "true" : "false") << "}";
        return o.str();
    }
};

void require(bool condition, const char* message) { if (!condition) throw std::runtime_error(message); }
void self_test() {
    Engine e("test"); unsigned seq = 0;
    auto send = [&](const std::string& s, Millis t) { return e.event("1 " + std::to_string(++seq) + " " + s, t); };
    require(!send("ARM test", 0), "startup must require healthy inputs");
    send("HB 0", 0); send("TEL 0 -8.65 115.22 0", 0); send("ARM test", 0);
    require(e.state == "NORMAL", "normal scenario");
    send("TEL 12 -8.65 115.22 0", 3000); require(e.state == "WARNING", "warning boundary");
    e.tick(6000); require(e.emergency && e.state == "EMERGENCY", "heartbeat escalation without host events");
    send("FAULT", 6001); require(e.state == "EMERGENCY", "sensor fault must not erase emergency");
    send("ACK", 6002); require(e.state == "SAFE_STATE", "output acknowledgement");
    require(!send("RECOVER wrong", 6003), "recovery authentication");
    send("HB 0", 6100); send("TEL 5 -8 115 0", 6100);
    require(!send("RECOVER test", 6100), "moving recovery denied");
    send("TEL 0 -8 115 0", 6200); send("RECOVER test", 6200); e.tick(7200);
    require(!e.emergency && e.state == "NORMAL", "recovery completion");
    send("SOS", 7300); require(e.emergency, "manual SOS");
    send("TEL 0 999 115 0", 7301); require(e.emergency && !e.sensor_valid, "invalid GPS during SOS");
    require(!e.event("1 1 HB 0", 7302), "replay rejected");
    require(!send("HB 1001", 7302), "stale heartbeat rejected");
    require(!send("SOS trailing", 7302), "trailing data rejected");
    require(!e.event(std::string(300, 'x'), 7302), "oversized message rejected");
    send("HB 0", 7400); send("TEL 0 -8 115 0", 7400); send("ACK", 7400); send("RECOVER test", 7400);
    send("FAULT", 7500); require(e.state == "EMERGENCY", "recovery fault re-latches output");
    Engine f("test"); f.event("1 1 HB 0", 0); f.event("1 2 TEL 0 0 0 0", 0); f.event("1 3 ARM test", 0);
    f.event("1 4 HB 0", 3000); require(f.state == "SENSOR_FAULT", "stale telemetry");
    f.event("1 5 TEL 0 0 0 0", 3001); require(f.state == "NORMAL", "sensor restoration");
    std::cout << "PASS: startup, normal, SOS, timeout, sensor faults, replay, validation, recovery\n";
}

int main(int argc, char** argv) {
    if (argc > 1 && std::string(argv[1]) == "--self-test") {
        try { self_test(); return 0; } catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
    }
    const char* secret = std::getenv("SEAGUARDIAN_TOKEN");
    if (!secret || !*secret) { std::cerr << "Set SEAGUARDIAN_TOKEN before starting.\n"; return 2; }
    auto log = std::make_shared<std::ofstream>(argc > 1 ? argv[1] : "seaguardian.jsonl", std::ios::app);
    if (!*log) { std::cerr << "Cannot open audit log.\n"; return 2; }
#ifndef _WIN32
    std::signal(SIGPIPE, SIG_IGN);
#endif
    // cin is tied to cout by default: even input reads would flush a blocked
    // stdout sink and prevent EOF detection. Each stream has its own owner.
    std::cin.tie(nullptr);
    AsyncOutput output([](const std::string& json) { std::cout << json << std::endl; return bool(std::cout); });
    AsyncOutput audit([log](const std::string& json) { *log << json << '\n'; log->flush(); return bool(*log); });
    Engine engine(secret);
    std::mutex mutex; std::deque<std::string> queue; bool eof = false, overflow = false;
    std::thread reader([&]() {
        std::string line; bool oversized = false; char ch = '\0';
        while (std::cin.get(ch)) {
            if (ch == '\n') {
                std::lock_guard<std::mutex> lock(mutex);
                if (queue.size() < 128) queue.push_back(oversized ? std::string(257, 'x') : line);
                else overflow = true;
                line.clear(); oversized = false;
            } else if (ch != '\r') {
                if (line.size() < 257) line += ch; else oversized = true;
            }
        }
        std::lock_guard<std::mutex> lock(mutex); eof = true;
    });
    auto start = std::chrono::steady_clock::now(); Millis last_publish = -250;
    std::string previous;
    unsigned long long record_id = 0;
    while (true) {
        Millis now = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - start).count();
        std::deque<std::string> batch; bool finished, flooded;
        { std::lock_guard<std::mutex> lock(mutex); batch.swap(queue); finished = eof; flooded = overflow; overflow = false; }
        auto publish = [&](const std::string& cause, long long processing_us) {
            auto json = engine.json(now); json.pop_back();
            json += ",\"cause\":\"" + cause + "\",\"processing_us\":" + std::to_string(processing_us)
                + ",\"record_id\":" + std::to_string(++record_id)
                + ",\"output_dropped\":" + std::to_string(output.dropped())
                + ",\"audit_dropped\":" + std::to_string(audit.dropped()) + "}";
            bool critical = cause != "local_tick" || previous != engine.state + ":" + engine.reason;
            output.enqueue(json, critical); audit.enqueue(json, critical);
            previous = engine.state + ":" + engine.reason; last_publish = now;
        };
        bool io_fault = output.unhealthy() || audit.unhealthy();
        if (io_fault != engine.runtime_fault) {
            engine.runtime_fault = io_fault;
            if (io_fault && !engine.emergency) engine.trip("runtime_io_fault");
            publish(io_fault ? "runtime_io_fault" : "runtime_io_restored", 0);
        }
        for (const auto& line : batch) {
            auto begin = std::chrono::steady_clock::now();
            bool accepted = engine.event(line, now);
            auto us = std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - begin).count();
            publish(accepted ? "event_accepted" : "event_rejected", us);
        }
        if (flooded) { ++engine.rejected; publish("input_queue_overflow", 0); }
        engine.tick(now);
        if (previous != engine.state + ":" + engine.reason || now - last_publish >= 250) publish("local_tick", 0);
        if (finished) {
            engine.transport_connected = false;
            engine.trip("transport_eof"); publish("transport_eof", 0);
            // No continued operation is claimed after this controlled exit.
            auto deadline = steady_ms() + 250;
            while ((!output.idle() || !audit.idle()) && steady_ms() < deadline)
                std::this_thread::sleep_for(std::chrono::milliseconds(2));
            std::_Exit(4);
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
    }
    reader.join();
}
