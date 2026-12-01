"""Fixed-main-Git one-to-one rename identities for formal compiler/source proofs."""
from ioscoverage.analysis.diff.git_diff_parser import parse_name_status_z


def unique_paths(repository,old_sha,current_sha):
    """Use Git's positive rename identity and veto every competing removed/added path."""
    statuses=parse_name_status_z(repository.diff_text(old_sha,current_sha)[0])
    sources={s.old_path for s in statuses if s.status in ('D','R')}
    targets={s.new_path for s in statuses if s.status in ('A','R')}
    cache={}
    def competing(a,b):
        key=a,b
        if key not in cache:
            cache[key]=any(s.status=='R' and s.old_path==a and s.new_path==b
                for s in parse_name_status_z(repository.rename_status(old_sha,current_sha,a,b)))
        return cache[key]
    return {s.new_path:s.old_path for s in statuses if s.status=='R' and
        not any(a!=s.old_path and competing(a,s.new_path) for a in sources) and
        not any(b!=s.new_path and competing(s.old_path,b) for b in targets)}
