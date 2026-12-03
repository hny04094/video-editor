import json,os
# (start, end, [chunks]) ; chunks split by word timing
S=[
(0.05,3.81,["오늘도 무릎이 아플까봐","러닝화를 신발장에 넣어두었습니다"]),
(4.41,7.15,["스포츠의학 학술지에 발표된 연구에 따르면"]),
(7.15,10.91,["초보러너의 30%는 6개월 안에 달리기를 그만두는데"]),
(10.91,13.33,["그 원인 1위는 바로 부상이라고 합니다"]),
(13.77,16.81,["사실 지금 이 순간에도 여러분 중 대다수는"]),
(16.81,19.37,["아픈 무릎 때문에 러닝을 못하고 계실 겁니다"]),
(19.79,22.45,["근데 이게 과연 정말 러닝의 문제일까요?"]),
(22.65,25.83,["과학적으로 증명된 사실에 의하면 그건 아닙니다"]),
(26.21,28.47,["무릎통증은 달리기 그 자체가 아닌"]),
(28.47,30.39,["잘못된 방법이기 때문입니다"]),
(30.89,32.67,["하버드대학의 연구결과에 따르면"]),
(32.67,35.25,["러닝은 실제로 발이 땅에 닿는 순간"]),
(35.25,39.41,["체중의 1.5배에서 3배에 달하는","충격을 만들어낸다고 합니다"]),
(39.61,41.61,["발 뒤꿈치가 땅에 닿는 순간"]),
(41.61,45.75,["무릎은 마치 망치로 얻어맞는 것처럼","그 충격을 받게 되죠"]),
(45.83,48.81,["그래서 우리가 그렇게 자주 무릎통증과"]),
(48.81,51.37,["장경인대염 같은 부상에 시달리는 것이죠"]),
(51.57,54.89,["그래서 오늘 저는 이 러닝 부상의 벽을 부수기 위한"]),
(54.89,56.71,["여러 사례들을 통해 검증된"]),
(56.71,60.67,["러닝머신으로 슬로우조깅하는 방법에 대한","이야기를 해보려고 합니다"]),
(60.91,63.99,["러닝머신 슬로우조깅은 부상을 방지할 뿐만 아니라"]),
(63.99,68.41,["추운 날씨 때문에 러닝을 못하고 계신 분들에게도","좋은 해결책입니다"]),
(68.85,71.21,["슬로우조깅은 편하게 대화할 수 있을 만큼"]),
(71.21,74.13,["웃으면서 달릴 수 있는 속도로 달리는 건데요"]),
(74.55,77.33,["그런데 슬로우조깅, 그냥 천천히만 뛰면 될까요?"]),
(77.61,78.43,["아닙니다"]),
(78.47,80.47,["속도만 줄이고 자세는 그대로면"]),
(80.47,82.37,["무릎에 오는 충격도 그대로예요"]),
(82.55,86.87,["그럼 지금부터 러닝머신 슬로우조깅 자세를","하나씩 살펴볼까요?"]),
(87.03,88.33,["먼저 무릎을 살짝"]),
(88.45,90.93,["굽히고 총총총총 좁은 보폭으로"]),
(90.93,92.37,["슬로우조깅을 시작합니다"]),
(92.77,95.83,["발의 절반 길이 정도로 최대한 보폭을 좁혀서"]),
(95.83,97.07,["바닥을 디뎌줍니다"]),
(97.23,99.39,["착지는 앞꿈치 부분으로 디뎌줍니다"]),
(99.61,102.19,["그렇다고 종아리나 발목에 힘을 주고"]),
(102.19,104.35,["발끝으로만 디디는 경우가 많은데"]),
(104.35,107.51,["그러면 종아리와 아킬레스건에 무리가 갈 수 있어요"]),
(107.71,109.59,["발목과 종아리에 힘을 빼고"]),
(109.59,111.23,["앞꿈치가 먼저 닿은 후"]),
(111.23,113.65,["뒤꿈치가 따라서 땅을 디디게 해주세요"]),
(113.83,115.51,["이제 상체로 올라가 볼까요?"]),
(115.95,120.23,["러닝머신에서는 계기판이나 발을 보느라","고개를 숙이기 쉬워요"]),
(120.37,121.99,["이렇게 고개가 숙여지면"]),
(121.99,123.81,["등과 허리도 따라서 굽고"]),
(123.81,125.43,["엉덩이도 뒤로 빠지면서"]),
(125.43,129.19,["자세가 무너지고","결국엔 관절에 오는 부하가 커집니다"]),
(129.33,131.77,["그래서 고개는 정면을 바라봐주세요"]),
]
def AUTO():
    import json,re
    FIX=[("슬로우 조깅","슬로우조깅"),("총총총총","총총총총"),("부상이 시달리는","부상에 시달리는")]
    segs=[x for x in json.load(open('tr.json')) if x['s']>=132.0]
    out=[]
    for x in segs:
        txt=x['t'].strip()
        for a,b in FIX: txt=txt.replace(a,b)
        txt=txt.rstrip('.')
        ws=x['w']
        if len(txt)<=24: out.append((x['s'],x['e'],[txt])); continue
        # split into ~equal chunks at word boundaries using word timings
        parts=max(2,-(-len(txt)//22))
        words=[]
        for w in ws:
            tk=w[2].strip()
            if words and (tk[:1] in '.,%' or words[-1][1].endswith('슬로우') or words[-1][1][-1:].isdigit() and tk[:1]=='.'):
                words[-1][1]+=('' if tk[:1] in '.,%' else ' ')+tk
            else: words.append([w[0],tk])
        for w in words:
            for a,b in FIX: w[1]=w[1].replace(a.split()[0],a.split()[0])
        tot=sum(len(w[1]) for w in words); acc=0; chunks=[[]]
        for w in words:
            if acc>=tot*len(chunks)/parts and len(chunks)<parts: chunks.append([])
            chunks[-1].append(w); acc+=len(w[1])+1
        for i,c in enumerate(chunks):
            t0=c[0][0] if i else x['s']; t1=chunks[i+1][0][0] if i+1<len(chunks) else x['e']
            tx=' '.join(w[1] for w in c)
            for a,b in FIX: tx=tx.replace(a,b)
            out.append((t0,t1,[tx.rstrip('.')]))
    return out
S+=AUTO()
words=[]
if os.path.exists('tr.json'):
    for seg in json.load(open('tr.json')): words+=seg['w']
out=[]
for s,e,ch in S:
    if len(ch)==1: out.append([s,e,ch[0]]); continue
    # find split time: total chars proportion, then snap to nearest word start
    tot=sum(len(c) for c in ch); t=s; bounds=[s]
    acc=0
    for c in ch[:-1]:
        acc+=len(c); est=s+(e-s)*acc/tot
        cand=[w[0] for w in words if s<w[0]<e]
        if cand: est=min(cand,key=lambda x:abs(x-est))
        bounds.append(est)
    bounds.append(e)
    for i,c in enumerate(ch): out.append([bounds[i],bounds[i+1],c])
# close small gaps
for i in range(len(out)-1):
    if out[i+1][0]-out[i][1]<0.5: out[i][1]=out[i+1][0]
    else: out[i][1]+=0.2
out[-1][1]=416.8
json.dump(out,open('subs.json','w'),ensure_ascii=False,indent=0)
for o in out:
    if '/' in o[2] or True: pass
print(len(out),'words' if words else 'nowords')
for o in out:
    print(f"{o[0]:.2f}-{o[1]:.2f} {o[2]}")
