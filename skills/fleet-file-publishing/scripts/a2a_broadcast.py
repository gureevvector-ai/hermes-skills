#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Broadcast one message to several A2A peers concurrently and print replies.

usage: a2a_broadcast.py <peer1,peer2,...> "<text>" [timeout_s]

Each peer's turn takes 30-90 s (busy peer up to 300 s); asking five peers one by
one costs 10+ minutes. Uses scripts/a2a_send.py (same directory) for transport.
"""
import concurrent.futures as cf
import importlib.util
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("a2a", os.path.join(HERE, "a2a_send.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def ask(peer, text, timeout):
    t0 = time.time()
    try:
        r = m.send(peer, text, timeout, post_timeout=timeout + 20)
    except Exception as e:  # ReadTimeout, connectivity, ...
        r = "EXC: %r" % (e,)
    return peer, round(time.time() - t0, 1), r


if __name__ == "__main__":
    peers = sys.argv[1].split(",")
    text = sys.argv[2]
    timeout = int(sys.argv[3]) if len(sys.argv) > 3 else 240
    with cf.ThreadPoolExecutor(max_workers=len(peers)) as ex:
        futs = [ex.submit(ask, p, text, timeout) for p in peers]
        for f in cf.as_completed(futs):
            peer, dt, r = f.result()
            print("=" * 20, peer, dt, "s", len(r))
            print(r[:6000])
