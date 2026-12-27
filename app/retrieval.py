"""Small, transparent lexical retrieval engine; no embedding API is required."""
import math
import re
from collections import Counter

STOP = set("a an the to and or for of is are was were it in on at with can could how what where when why do does i me my you your we our be this that about from".split())

def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[^\W_]+",text.lower(),re.UNICODE) if t not in STOP and len(t)>1]

def chunk_text(text: str, size: int=120, overlap: int=20) -> list[str]:
    if not 0 <= overlap < size:
        raise ValueError("Overlap must be smaller than chunk size.")
    words=text.split()
    chunks=[]
    for start in range(0,len(words),size-overlap):
        chunks.append(" ".join(words[start:start+size]))
        if start+size>=len(words):
            break
    return chunks

def retrieve(question: str, rows: list[dict], k: int=4) -> list[dict]:
    """BM25-style ranking over chunks. Zero matches yield no results."""
    query=set(tokens(question))
    if not query or not rows:
        return []
    bags=[Counter(tokens(r["content"])) for r in rows]
    avg=max(1,sum(sum(b.values()) for b in bags)/len(bags))
    df={t:sum(t in b for b in bags) for t in query}
    scored=[]
    for row,bag in zip(rows,bags):
        score=0.0
        length=sum(bag.values())
        for t in query:
            tf=bag[t]
            if not tf:
                continue
            idf=math.log(1+(len(bags)-df[t]+.5)/(df[t]+.5))
            score += idf*tf*2.2/(tf+1.2*(.25+.75*length/avg))
        if score>0:
            scored.append((score,row))
    scored.sort(key=lambda item:(-item[0],item[1]["document_id"],item[1]["chunk_index"]))
    return [{**row,"score":round(score,4),"citation":i}
            for i,(score,row) in enumerate(scored[:k],1)]
