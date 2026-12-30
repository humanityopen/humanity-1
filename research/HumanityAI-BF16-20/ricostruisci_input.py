"""Replication of the synthetic prompts, labels and data hashes. Standard library only.
HumanityAI · SPDX-License-Identifier: Apache-2.0
No model, external libraries, download or tokenizer files needed for the default check.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import random
import re
import sys

ROOT=Path(__file__).resolve().parent
ENC=ROOT/"dati"/"codifiche.json"
TOK_HASH={"8":"aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4",
          "30":"19564a48c4f71a2a1b937cce34c737a1e662b171c5f5d7edf641a15cd896f07d"}
PROMPTS=(
    ("Calcola a+b per le righe da 000 a 007. Rispondi con riga e totale.",
     "Compute a+b for rows 000 to 007. Reply with row and total."),
    ("Riporta ogni somma come id|a+b=totale, in ordine. Ignora z.",
     "Return each sum as id|a+b=total. Keep the order. Ignore z."))
END="<|im_end|>"
TAIL=END+"\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
PAD="<|endoftext|>"
SPECIAL=re.compile(r"(<\|im_start\|>|<\|im_end\|>|<\|endoftext\|>|<think>|</think>)")
# ASCII subset sufficient for the three synthetic protocols (no apostrophes).
PIECES=re.compile(r"[^\r\nA-Za-z0-9]?[A-Za-z]+|[0-9]| ?[^\sA-Za-z0-9]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+")


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def head(extended,lang):
    return ("<|im_start|>user\n"+PROMPTS[extended][lang]+"\nid|a|b"+
            ("|z" if extended else "")+"\n")


def bpe_from(path,kind):
    """Optional independent ASCII-only BPE for the two pinned external tokenizer files."""
    path=Path(path)
    check(path.is_file() and path.stat().st_size<16000000,"unexpected tokenizer file")
    raw=path.read_bytes()
    check(sha(raw)==TOK_HASH[kind],"unexpected tokenizer revision")
    doc=json.loads(raw)
    model=doc["model"]
    check(model["type"]=="BPE","BPE required")
    vocab=model["vocab"]
    special={x["content"]:x["id"] for x in doc["added_tokens"]}
    # Keep only candidate merges appearing in these exact ASCII fragments.
    texts=[head(e,i) for e in range(2) for i in range(2)]+[TAIL]
    def visible(piece):
        return piece.replace(" ","Ġ").replace("\n","Ċ")
    span=[visible(word) for t in texts for chunk in SPECIAL.split(t)
          if chunk not in special for word in PIECES.findall(chunk)]
    grams={x[i:j] for x in set(span) for i in range(len(x)) for j in range(i+2,len(x)+1)}
    ranks={}
    for pos,item in enumerate(model["merges"]):
        a,b=item.split(" ") if isinstance(item,str) else item
        if a+b in grams:
            ranks[a,b]=pos
    @lru_cache(maxsize=256)
    def encode_piece(piece):
        bits=list(visible(piece))
        while len(bits)>1:
            rank,i=min((ranks.get((bits[i],bits[i+1]),10**9), i) for i in range(len(bits)-1))
            if rank==10**9:
                break
            bits[i:i+2]=["".join(bits[i:i+2])]
        return tuple(vocab[x] for x in bits)
    def encode(text):
        check(text.isascii() and "'" not in text,"unrecognized input alphabet")
        ids=[]
        for chunk in SPECIAL.split(text):
            if chunk in special:
                ids.append(special[chunk])
            else:
                pieces=PIECES.findall(chunk)
                check("".join(pieces)==chunk,"ASCII segmentation error")
                for piece in pieces:
                    ids.extend(encode_piece(piece))
        return ids
    return encode


def derive(encode):
    # Store only outputs for our fixed headers, suffixes and arithmetic alphabet.
    chars={x:encode(x) for x in "0123456789|+=\n"}
    check(all(len(x)==1 for x in chars.values()),"unexpected symbol lengths")
    return dict(headers=[[encode(head(e,i)) for i in range(2)] for e in range(2)],
                suffix=encode(TAIL),end=encode(END),pad=encode(PAD),arithmetic=chars)


def rebuild(coding,length,effective,full=None):
    """The first two groups warm up, groups 2 through 6 are measured."""
    check((length,effective) in {(512,2),(1024,8),(1536,2)},"unknown protocol")
    rows={512:8,1024:32,1536:49}[length]
    extended=int(length>512)
    char={k:v[0] for k,v in coding["arithmetic"].items()}
    rng=random.Random(46081+11)
    draw=lambda:(rng.randrange(100,480),rng.randrange(100,480))
    digest=hashlib.sha256()
    per_update=[]
    for group in range(7):
        used,targets,rows_given,windows=0,0,0,0
        for seq in range(effective):
            lang=seq%2
            fields=[draw() for _ in range(rows)]
            # Verify sums independently, column by column, including carry.
            out=[]
            for n,(a,b) in enumerate(fields):
                digits=[]
                carry=0
                for shift in (1,10,100):
                    carry,digit=divmod(a//shift%10+b//shift%10+carry,10)
                    digits.append(str(digit))
                total="".join(reversed(digits))
                check(carry==0 and int(total)==a+b,"bad arithmetic")
                out.append(f"{n:03d}|"+(f"{a}+{b}=" if extended else "")+total)
            output="\n".join(out)
            answer=[char[x] for x in output]+coding["end"]
            check(len(answer)==rows*(16 if extended else 8),"format changed")
            hdr=coding["headers"][extended][lang]
            suffix=coding["suffix"]
            if not extended:
                # The original generator consumes one extra draw on the failed extension.
                while True:
                    pair=draw()
                    if len(hdr)+(len(fields)+1)*12+len(suffix)+len(answer)>length:
                        break
                    fields.append(pair)
            body="".join(f"{i:03d}|{a}|{b}"+(f"|{i%5}" if extended else "")+"\n"
                         for i,(a,b) in enumerate(fields))
            inputs=hdr+[char[x] for x in body]+suffix
            if full is not None:
                prompt=head(extended,lang)+body+TAIL
                check(full(prompt+output+END)==inputs+answer,"whole-text encoding mismatch")
                check(full(prompt)==inputs and full(output+END)==answer,"split encoding mismatch")
            n=len(inputs)+len(answer)
            check(n<=length and len(inputs)>1,"window overflow")
            x=inputs+answer+coding["pad"]*(length-n)
            y=[-100]*length
            y[len(inputs):n]=answer
            check(len(x)==len(y)==length and all(yy==-100 or xx==yy for xx,yy in zip(x,y)),"labels")
            check(sum(a!=-100 for a in y[1:])==len(answer),"causal shift")
            digest.update(json.dumps([x,y],separators=(",",":")).encode("ascii"))
            used+=n;targets+=len(answer);rows_given+=len(fields);windows+=length
        per_update.append(dict(supervised=targets,processed=used,padded=windows,
                               sums=effective*rows,arithmetic_digits=effective*rows*3,input_rows=rows_given))
    check(all(x==per_update[0] for x in per_update),"unexpected variable token counts")
    return dict(data_sha256=digest.hexdigest(),groups=len(per_update),rows_per_answer=rows,
                per_update=per_update[0])


def validate(coding,full=None):
    return {str(n):rebuild(coding,n,b,full) for n,b in [(512,2),(1024,8),(1536,2)]}


def main(args):
    coding=json.loads(ENC.read_bytes())
    summary=validate(coding)
    if args:
        check(len(args)==3 and args[0]=="--tokenizer","use --tokenizer 8 path or --tokenizer 30 path")
        enc=bpe_from(args[2],args[1])
        check(derive(enc)==coding,"tokenization changed")
        check(validate(coding,enc)==summary,"different data")
    print(json.dumps(summary,indent=2,sort_keys=True))


if __name__=="__main__":
    main(sys.argv[1:])

