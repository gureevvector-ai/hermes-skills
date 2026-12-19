#!/usr/bin/env python3
"""Send a message to a local A2A peer (Hermes) and print the reply text.
usage: a2a_send.py <peer> "<text>" [timeout_s]
Peers come from ~/.hermes/config.yaml (a2a_agents: url + auth.token).
"""
import json, re, sys, time, uuid
import requests


def load_peers(path='/home/hermes/.hermes/config.yaml'):
    txt = open(path, encoding='utf-8').read()
    i = txt.find('\na2a_agents:')
    if i < 0:
        return {}
    out, cur, in_auth = {}, None, False
    for line in txt[i + 1:].splitlines()[1:]:
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        if indent == 0:
            break
        s = line.strip()
        if indent == 2 and s.endswith(':'):
            cur = s[:-1]
            out[cur] = {'auth': {}}
            in_auth = False
        elif cur and s.startswith('url:'):
            out[cur]['url'] = s.split(':', 1)[1].strip().strip('\'"')
        elif cur and s.startswith('auth:'):
            in_auth = True
        elif cur and s.startswith('token:') and in_auth:
            out[cur]['auth']['token'] = s.split(':', 1)[1].strip().strip('\'"')
    return out


peers = load_peers()


def send(peer, text, timeout=600, post_timeout=None):
    c = peers[peer]
    url = c['url'].rstrip('/') + '/'
    hdr = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    tok = (c.get('auth') or {}).get('token')
    if tok:
        hdr['Authorization'] = 'Bearer ' + tok
    payload = {
        'jsonrpc': '2.0', 'id': '1', 'method': 'SendMessage',
        'params': {'message': {'role': 'user', 'messageId': uuid.uuid4().hex,
                               'parts': [{'kind': 'text', 'text': text}]}},
    }
    # The gateway answers synchronously after the peer's turn: the submit POST must
    # wait about as long as the task itself (120 s cut off answers that take longer).
    pt = post_timeout or max(120, min(timeout, 600))
    r = requests.post(url, json=payload, headers=hdr, timeout=pt)
    r.raise_for_status()
    d = r.json()
    if 'error' in d:
        return 'ERROR: ' + json.dumps(d['error'], ensure_ascii=False)[:500]
    res = d.get('result', {})
    task = res.get('task') or res
    tid = task.get('id') or res.get('id')
    deadline = time.time() + timeout
    while True:
        out = []
        for a in (task.get('artifacts') or []):
            for p in a.get('parts', []):
                t = p.get('text') or p.get('data')
                if t:
                    out.append(str(t))
        # states arrive as TASK_STATE_COMPLETED / TASK_STATE_WORKING — normalize
        state = (task.get('status') or {}).get('state', '')
        state = state.lower().replace('task_state_', '').replace('_', '')
        if out and state in ('completed', 'inputrequired', '', 'submitted'):
            return '\n'.join(out)
        if state in ('completed', 'failed', 'canceled', 'rejected'):
            return '\n'.join(out) or ('STATE: ' + state + ' ' + json.dumps(task.get('status', {}), ensure_ascii=False)[:300])
        if time.time() > deadline:
            return '\n'.join(out) or 'TIMEOUT state=%s' % state
        time.sleep(3)
        p2 = {'jsonrpc': '2.0', 'id': '2', 'method': 'GetTask', 'params': {'id': tid}}
        rr = requests.post(url, json=p2, headers=hdr, timeout=60)
        dd = rr.json()
        res = dd.get('result', {})
        task = res.get('task') or res


if __name__ == '__main__':
    peer = sys.argv[1]
    text = sys.argv[2]
    to = int(sys.argv[3]) if len(sys.argv) > 3 else 600
    print(send(peer, text, to))
