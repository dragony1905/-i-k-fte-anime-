#!/bin/bash
# Çekirdek testleri: ct.sh [grup]; ayrıntı /tmp/t.txt. 10 dakikaya kadar sürebilir
[ -d /tmp/kt ] || { mkdir -p /tmp/kt && cmake -S /home/claude/oyun/Tests -B /tmp/kt -DCMAKE_BUILD_TYPE=Release >/dev/null; }
cd /tmp/kt && cmake . >/dev/null; cmake --build /tmp/kt -j4 2>&1 | grep -E "error|warning" | head -20
timeout 560 $(find /tmp/kt -name kofte_tests -type f) $1 > /tmp/t.txt; grep -E "BAŞARISIZ" /tmp/t.txt | sort | uniq -c | cut -c1-240 | head -20; tail -1 /tmp/t.txt
