import json
import pytest
import test_roadmap_candidate_run as R
import test_roadmap_candidate_review as V
import test_roadmap_version_promotion as P
from plan_tool import shell, roadmap_candidate_run as run, roadmap_candidate_review as rv
from plan_tool.roadmap_feedback_ledger import *
SLUG=R._SLUG

@pytest.fixture(autouse=True)
def no_backend(monkeypatch):
    def boom(*a,**k): raise AssertionError('real backend')
    monkeypatch.setattr(shell,'claude_invoke',boom)

def add_item(tmp_path, version_id, iid):
    """Force an eligible open item bound to the current source."""
    plans=tmp_path/'plans'
    path=run.roadmap_feedback_ledger_path(plans,SLUG)
    led=run.load_ledger(path)
    res=run._load_resolved_version(plans_dir=plans,slug=SLUG,version_id=version_id)
    item=R._batch_item(res,iid,"entity-order")
    groups=list(led.reviewer_feedback_groups)
    for i,g in enumerate(groups):
        if g.predecessor_version_id==version_id:
            groups[i]=g.model_copy(update={'items':(*g.items,item)}); break
    else:
        groups.append(ReviewerFeedbackGroup(predecessor_version_id=version_id,items=(item,)))
    path.write_bytes(render_ledger(led.model_copy(update={'reviewer_feedback_groups':tuple(groups)})))

def probe(tmp_path, monkeypatch, label, force=True):
    plans=tmp_path/'plans'
    adm=run.load_candidate_admission(plans_dir=plans,slug=SLUG)
    root=run.load_accepted_version(plans_dir=plans,slug=SLUG)
    act=adm.active_candidate_version_id if adm else None
    if force: add_item(tmp_path, act or root.record.version_id, f"probe-{label}".replace('_','-'))
    stored=run.load_stored_candidate_proposal(plans_dir=plans,slug=SLUG,candidate_version_id=act) if act else None
    seen=[]
    real=run.build_candidate_context
    def cap(*a,**k):
        r=real(*a,**k); seen.append(r); return r
    calls=[]
    with monkeypatch.context() as m:
        m.setattr(run,'build_candidate_context',cap)
        out=run.run_initial_candidate_proposal(SLUG,"domain:x",repo_root=tmp_path,plans_dir=plans,
            invoker=lambda p:(calls.append(1),(1,""))[1])
    cap_=seen[-1].capsule if seen else None
    line=f"STATE {label}: active={act and act[:8]} outcome={out.outcome} detail={out.detail!r} calls={len(calls)}"
    if stored and cap_:
        old=stored.evidence.batch_receipt
        line+=f" stored.source={old.source.version_id[:8]} new.source={cap_.receipt.source.version_id[:8]} equal={old==cap_.receipt}"
    else:
        line+=f" capsule={'yes' if cap_ else 'no'}"
    print(line)

def test_none(tmp_path, monkeypatch):
    R._seed_batch_ledger(tmp_path,monkeypatch)
    probe(tmp_path,monkeypatch,"no-active",force=False)

@pytest.mark.parametrize('force',[False,True])
def test_initial(tmp_path,monkeypatch,force):
    R._store_first_batch_candidate(tmp_path,monkeypatch)
    probe(tmp_path,monkeypatch,f"active-initial-{force}",force)

@pytest.mark.parametrize('force',[False,True])
def test_edit(tmp_path,monkeypatch,force):
    R._seed_batch_ledger(tmp_path,monkeypatch)
    p=R._run_batch(tmp_path,V._structural_batch_delta())
    d=V._structural_batch_delta(); d["operations"][0]["row"]["fields"][0]["name"]="owner"
    e=rv.decide_structural_candidate(SLUG,p.candidate.version_id,"edit",correction="Call the field owner.",
        repo_root=tmp_path,plans_dir=tmp_path/'plans',invoker=lambda _:(0,json.dumps(d)))
    assert e.outcome=='stored',e.detail
    adm=run.load_candidate_admission(plans_dir=tmp_path/'plans',slug=SLUG)
    assert adm.active_candidate_version_id!=p.candidate.version_id
    probe(tmp_path,monkeypatch,f"active-edit-{force}",force)

@pytest.mark.parametrize('force',[False,True])
@pytest.mark.parametrize('seal',[False,True])
def test_replacement(tmp_path,monkeypatch,force,seal):
    root,initial,inv=V._batch_review(tmp_path,monkeypatch)
    rid=V._stored_replacement_id(tmp_path,inv)
    if seal: assert rv.seal_review(SLUG,rid,plans_dir=tmp_path/'plans').outcome=='stored'
    probe(tmp_path,monkeypatch,f"replacement-seal{seal}-{force}",force)

@pytest.mark.parametrize('force',[False,True])
def test_released(tmp_path,monkeypatch,force):
    root,c=R._store_first_batch_candidate(tmp_path,monkeypatch)
    r=rv.reject_candidate_review(SLUG,c.version_id,plans_dir=tmp_path/'plans')
    assert r.outcome=='stored',r.detail
    probe(tmp_path,monkeypatch,f"released-{force}",force)

@pytest.mark.parametrize('force',[False,True])
def test_promoted(tmp_path,monkeypatch,force):
    R._seed_batch_ledger(tmp_path,monkeypatch)
    from plan_tool import roadmap_version_promotion as vp
    monkeypatch.setattr(vp,'check_complete_roadmap_gates',P._green_gates)
    first=R._run_batch(tmp_path,R._FIRST_BATCH_DELTA)
    q=rv.generate_candidate_question(SLUG,first.candidate.version_id,repo_root=tmp_path,plans_dir=tmp_path/'plans',invoker=lambda _:(0,V._batch_question_response()))
    rv.record_reviewer_answer(SLUG,q.question_inventory.question.question_id,V._BATCH_ANSWER,plans_dir=tmp_path/'plans')
    rid=V._stored_replacement_id(tmp_path,q.question_inventory)
    s=rv.seal_review(SLUG,rid,plans_dir=tmp_path/'plans'); assert s.outcome=='stored',s.detail
    pass
    res=P._promote(tmp_path,s.seal.seal_id); print("promote",getattr(res,'outcome',res.__class__.__name__))
    adm=run.load_candidate_admission(plans_dir=tmp_path/'plans',slug=SLUG)
    head=run.load_accepted_version(plans_dir=tmp_path/'plans',slug=SLUG)
    print("head is replacement", head.record.version_id==rid, "pointer", adm and adm.active_candidate_version_id and adm.active_candidate_version_id[:8])
    probe(tmp_path,monkeypatch,f"promoted-{force}",force)

def test_chain(tmp_path,monkeypatch):
    R._store_first_batch_candidate(tmp_path,monkeypatch)
    plans=tmp_path/'plans'
    a=run.load_candidate_admission(plans_dir=plans,slug=SLUG).active_candidate_version_id
    add_item(tmp_path,a,"chain-item")
    d={"operations":[],"responses":[{"item_id":"chain-item","response":"ok"}],"derived_feedback":[{"context_id":"derived-two","content":"more"}]}
    second=R._run_batch(tmp_path,d); assert second.outcome=='stored',second.detail
    probe(tmp_path,monkeypatch,"active-second-generation",True)
