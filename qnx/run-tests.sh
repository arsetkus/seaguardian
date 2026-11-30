#!/bin/sh
echo SEAGUARDIAN_QNX_PLATFORM_BEGIN
uname -a || exit 1
echo SEAGUARDIAN_QNX_SELFTEST_BEGIN
seaguardian --self-test
result=$?
echo SEAGUARDIAN_QNX_SELFTEST_EXIT=$result
if [ "$result" != 0 ]; then
    echo SEAGUARDIAN_QNX_TESTS_FAILED
    exit 1
fi
echo SEAGUARDIAN_QNX_TIMER_BEGIN
export SEAGUARDIAN_TOKEN=guest-selftest-only
{
    echo '1 1 HB 0'
    echo '1 2 TEL 0 -8.65 115.22 0'
    echo '1 3 ARM guest-selftest-only'
    sleep 7
} | seaguardian /tmp/seaguardian-timer.jsonl
result=$?
echo SEAGUARDIAN_QNX_TIMER_EXIT=$result
echo SEAGUARDIAN_QNX_TIMER_EXPECTED_EXIT=4
# EOF now latches a transport fault and exits with explicit degraded status.
if [ "$result" != 4 ]; then
    echo SEAGUARDIAN_QNX_TESTS_FAILED
    exit 1
fi
grep 'operator_presence_timeout' /tmp/seaguardian-timer.jsonl >/dev/null
if [ "$?" != 0 ]; then
    echo SEAGUARDIAN_QNX_TESTS_FAILED
    exit 1
fi
echo SEAGUARDIAN_QNX_TESTS_PASSED
