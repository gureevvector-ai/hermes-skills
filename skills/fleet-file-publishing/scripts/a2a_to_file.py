#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Send text to an A2A peer and save the whole reply to a file.

usage: a2a_to_file.py <peer> <msgfile> <outfile> [timeout_s]

Why: a long reply (base64, JSON, archive dump) printed through a shell pipe
(`| head -N`) or captured into a shell variable gets cut on the way. Write it
to disk first, then read the file. Peers may answer slowly (minutes), so the
POST timeout tracks the timeout; a ReadTimeout from a previous attempt does
not mean the peer failed to do the work — ask for status instead of resending.
"""
import sys
import importlib.util


def load_send():
    # a2a_send.py лежит рядом (тот же scripts/)
    spec = importlib.util.spec_from_file_location(
        "a2a", __file__.rsplit("/", 1)[0] + "/a2a_send.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    peer, msgfile, outfile = sys.argv[1], sys.argv[2], sys.argv[3]
    timeout = int(sys.argv[4]) if len(sys.argv) > 4 else 240
    text = open(msgfile, encoding="utf-8").read()
    r = load_send().send(peer, text, timeout, post_timeout=timeout + 20)
    open(outfile, "w", encoding="utf-8").write(r)
    print("saved", outfile, len(r), r[:200].replace("\n", " "))
