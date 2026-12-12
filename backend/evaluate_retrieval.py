"""Offline keyword baseline. Only synthetic posts, no network or application database."""
import json
from pathlib import Path
from app.assistant_service import choose_works, recommendation_intent
from app.models import Post, Look


def evaluate():
    cases=json.loads((Path(__file__).parent/"evaluation/cases.json").read_text(encoding="utf8"))
    rows=[(Post(id=i,title=name,tags=tags), Look(name=name,nails={},shape="almond"))
          for i,name,tags in [(1,"奶茶通勤",["通勤"]),(2,"深红",["红色"]),(3,"银色派对",["派对"])]]
    hits=correct=matched=returned=expected=positive=0
    for case in cases:
        query=case["query"]
        intent=recommendation_intent(query,False)
        correct += intent == case["intent"]
        actual={row[0].id for row in choose_works(rows,[],query,{})[:3]} if intent=="recommend" else set()
        wanted=set(case["relevant"])
        hits += bool(actual & wanted)
        positive += bool(wanted)
        matched += len(actual & wanted)
        returned += len(actual)
        expected += len(wanted)
    return dict(cases=len(cases), intent_accuracy=correct/len(cases), hit_at_3=hits/max(positive,1),
                precision=matched/max(returned,1), recall=matched/max(expected,1))


if __name__=="__main__":
    print(json.dumps(evaluate()))
