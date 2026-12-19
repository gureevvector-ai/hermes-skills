import sys, time
sys.path.insert(0, '/home/hermes/.hermes/hermes-agent')
from tools.skills_hub import TapsManager
from tools.skills_hub_github import GitHubSource, GitHubAuth

a = GitHubAuth()
print('auth', a.auth_method(), a.is_authenticated(), flush=True)
s = GitHubSource(auth=a, extra_taps=TapsManager().list_taps())
t0 = time.time()
for tap in s.taps:
    t1 = time.time()
    try:
        items = s._list_skills_in_repo(tap['repo'], tap.get('path', ''), tap.get('bucket'))
    except Exception as e:
        items = []
        print('ERR', tap['repo'], repr(e), flush=True)
    print('%-70s %3d  %5.1fs' % (tap['repo'][:70], len(items), time.time() - t1), flush=True)
print('TOTAL %.1fs' % (time.time() - t0), flush=True)
print('SEARCH', [r.identifier for r in s.search('branded-social-posters', limit=10)], flush=True)
