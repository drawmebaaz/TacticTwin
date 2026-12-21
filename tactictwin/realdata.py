"""Build multi-match corpus from already-downloaded SkillCorner open-data files.

No silent network fetch and no inference of unannotated pass outcomes.
"""
from pathlib import Path
import json
from collections import Counter
from .skillcorner import load_skillcorner, find_match_files
from .schema import save_jsonl
from .events import extract_explicit_passes, save_passes_csv


def discover_matches(root):
    root=Path(root)
    folders=(root/'data'/'matches',root/'matches',root)
    base=next((p for p in folders if p.is_dir() and any(p.glob('*/*_match.json'))),None)
    if base is None:
        raise FileNotFoundError(f'No SkillCorner match folders under {root}; clone repository with git-lfs')
    return sorted(p.name for p in base.iterdir() if p.is_dir() and (p/f'{p.name}_match.json').is_file())


def import_corpus(root,out,match_ids=None,limit_matches=None,max_frames=0,strict=False):
    root,out=Path(root),Path(out);out.mkdir(parents=True,exist_ok=True)
    ids=list(match_ids) if match_ids else discover_matches(root)
    if limit_matches is not None: ids=ids[:limit_matches]
    all_labels=[]; reports={};written=[]
    states_path=out/'states.jsonl'
    with states_path.open('w',encoding='utf8') as sink:
        for match in ids:
            try:
                meta,tracking=find_match_files(root,match)
                frames=load_skillcorner(meta,tracking,stride=1,
                       max_frames=None if max_frames==0 else max_frames)
                if not frames:raise ValueError('empty tracking')
                for frame in frames:
                    from .schema import frame_to_dict
                    sink.write(json.dumps(frame_to_dict(frame),allow_nan=False)+'\n')
                events=meta.with_name(f'{match}_dynamic_events.csv')
                report={'frames':len(frames),'event_file':str(events)}
                if events.is_file():
                    labels,audit=extract_explicit_passes(events,meta,frames)
                    all_labels.extend(labels);report.update(audit)
                else:
                    report['warning']='No dynamic events: no supervised pass labels from this match'
                reports[match]=report;written.append(match)
            except (FileNotFoundError,ValueError,KeyError,json.JSONDecodeError) as exc:
                reports[match]={'error':str(exc)}
                if strict: raise
    save_passes_csv(all_labels,out/'explicit_line_breaking_passes.csv')
    details={'source':'skillcorner','match_ids_imported':written,
             'frames_jsonl':str(states_path),'pass_labels_csv':str(out/'explicit_line_breaking_passes.csv'),
             'labels':len(all_labels),'per_match':reports,
             'warning':'Not every pass: line-breaking subset only; manually audit timing and event identity. No benchmark claims.'}
    (out/'import_report.json').write_text(json.dumps(details,indent=2),encoding='utf8')
    return details
