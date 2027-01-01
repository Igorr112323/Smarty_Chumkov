"""Conservative, reversible checks for a complete statement and a missing prerequisite."""
from .evidence34 import _regex66
_rx66=_regex66((('\\b(?:не только|вряд ли|наверное|вероятно|возможно|предположительно|может быть|если бы|мог бы|по-видимому)\\b', 0), ('[а-я]+(?:ый|ая|ой|ое|ий|яя|ее|ие|ые) [а-я]+', 0), ('\\b(?:в|во|взо|вы|до|за|из|на|над|о|об|обо|от|ото|пере|по|под|подо|при|про|раз|разо|с|со|у)?(?:ш(?:ел|л[иао])|(?:лет|сид|гор|гляд|смотр|шум)ел[аио]?)\\b', 0), ('\\b(?:в|во|взо|вы|до|за|из|на|над|о|об|обо|от|ото|пере|по|под|подо|при|про|раз|разо|с|со|у)?(?:вез|нес|гас|мерз|рос|исчез|лег|мок|плыл|брел|замер|сел|взял|был|стал|спал|вел)(?:ла|ли|ло|а|и|о)?\\b', 0), ('\\b[а-я]{3,}ен\\b', 0), ('\\b(?:[а-я]{3,}(?:ает|яет|ует|ается|яется|уется|ится|ятся|ются|ется|ят|ют|ут|ит|ет|нули|нула|нуло|нул|али|или|ила|ала|ало|алось|илось|ились|ались|ался|ился|ал|ил|ан|ена|ены|ено)|есть|был|была|было|были|нет|можно|нельзя|доступен|открыт|закрыт)\\b', 0), ('((?:(?:только |лишь )?если|только при|лишь при|при условии|при наличии|в случае|за исключением|кроме|при(?= [а-я]{3,}(?:ии|ке|ости|тии)\\b))) ([^,]+), (?:то )?([^,]+)', 0), ('([^,]+?)(,?) ((?:(?:только |лишь )?если|только при|лишь при|при условии|при наличии|в случае|за исключением|кроме|при(?= [а-я]{3,}(?:ии|ке|ости|тии)\\b))) ([^,]+)', 0), ('\\b(?:или|либо)\\b', 0), ('\\b(?:(?:данны[ех]|сведени[яй]|информаци[яию]|подтверждени[яй]|подробност[ие]й?)\\b.{0,80}?\\b(?:нет|отсутствуют|отсутствует|не найден[ыо]?)|не (?:сообщается|упоминается|сказано|говорится|указано|подтверждено)|нет (?:данных|информации|сведений)|неизвестно|недостаточно сведений|сомнительно|по неподтвержденным данным)\\b', 0), ('^([а-я]{3,})\\s+(.*)$', 0), ('\\b(?:если|или|либо|не|нет|и|как|хотя|лишь|только|кажд\\w*|все\\w*|ни|нигде|никто|никому|ничто|никог\\w+|ничег\\w+|никак\\w*|ничь\\w*|до|после|раньше|позже|между|вместо|потому|чем|против|больше|меньше|без|из|по|при|над|в|во|на|со?|о|от|к|у|для|за)\\b', 0), ('[а-я]+(?: [а-я]+){2,13}', 0), ('(?:у|ю|ом|ами|ение|ание|ий)$', 0), ('[а-я]{3,}(?:л|ла|ли|ло|ет|ит|ют|ят)', 0), ('[а-я]{3,}(?:ан|ана|ано|аны)', 0), ('л[ао]?$', 0), ('н[аоы]?$', 0), ('\\b(?:все|всем|всех|всеми|каждый|каждая|каждое|любой|любому|любая|всегда|везде)\\b', 2), ('(?:только|лишь|исключительно)(?: [а-я]{3,}){0,3}', 0), ('\\b(?:если|бы|не|или|либо)\\b', 0), ('при [а-я]{3,}(?:ании|ении|тии) [а-я-]+(?: [а-я-]+){0,4}', 0), ('\\b(?:не|нет|либо|или|бы|если)\\b', 0), ('\\b(?:или|либо)\\b', 0)),((32, 0, 222), (32, 0, 95), (32, 0, 477), (32, 0, 430), (32, 0, 25), (32, 0, 521), (32, 3, 318), (32, 4, 316), (32, 0, 32), (32, 0, 624), (32, 2, 45), (32, 0, 556), (32, 0, 35), (32, 0, 148), (32, 0, 73), (32, 0, 41), (32, 0, 26), (32, 0, 104), (34, 0, 265), (32, 0, 164), (32, 0, 57), (32, 0, 103), (32, 0, 66), (32, 0, 32)),'78daed585b6c1c67159eb16777321e6fd68eedac9dc4c9a621178243d7978dd7de4bbceba44ee2e06d7252da527e73732134a6c5100aac10e95582875442aa68d5aae2f28054554208c4030f880a21d437847840aa008907241eb83c20f18040c339e79fd99dd999dd1d5f71c24c14cff9cf7fe6ffcf39ffb97cff260f9cb87c15c4f2cae33757d76e3d5d33ccbdc9befe7d0343a9e19183c74fece949f078707f6af8c0c953573525de17efd187445164455a544449e4c515312b4af0b37e3121e644554ce1445ee4e0fb032895416616d94594ccc2eb03f6b084721562c2d7885512d3a2807fcf32eb0bc7c43994c9e24ae778039ac8a17c963723916b295b3e8becb418178bf8be02f97e64946977c984d349969bb487074778c533b8650e57cff16441cc439712ef51d1ba98b5d6a35a976337335545d5755c76066675b4a20a933acacec098ce961cd7f1eb1938aca3215548e9b86f16fa88990583becbe29a22ed5a8d96efee8df7acbe832bc7c404bcad93e5f013035fd348fc80c68bf0a68e9a95e0bb3a3233f03a2d390d2febe44bb863b04ba7e085188adc2655c6e14b06bd70fc148d2b7083c67832f01113ad256f67e1ba4e86c3070cb67f0ace9b9240de8cc1dece414612253869e02b83bb1e362581bc819828c35e1d9d5b02d49e3cb6a2df101775b23c0f1ffe90c85fbe7ea24b5195ad7d701ff8ceb77403cf148f1ab2066a80470763061e6a49ccc13113893c851d0c2770b2c0c6cf8169888b625e14e81850c3b54715755b1454ebb1d36dde53876b70aa4ec3f70c4ef632bc412ecf20f1b2895ea6ada7e1eb062773199e49a02965b1c09f7c5e1ed7243c61f079ccc2c748a53ca6451e3e68a23d731c358b0972835c0c4a74b4c4cd9aecb32a92a70d4eed3c1c3571b282b279d84fe439264da9631ef55d7d2fe76b1efd7844e7f2334caf12f4c790d51b43864e6e45cb9c4c8ff7acf5743bd989cb14ed63c409fd73ae29f4448683ef31039522e29a819145c4a5849c428daa5048c8691edc9f90223cb8cfe4f24564cae4ca4764af29966c5235ebb2ffa48a5281bfeb34097fd671990afc9102a502efeabceb6f4c3c917936f21d87ccc04f1db2043f3424096f92ea24f76d031720e2154964e02539958117255182af2424816a5c81a7122c27071f97831c0f1e92627270d1e401295e345988c8099d8fe77da4751ede43a3228c1ae463dc7050128b747c59aee698e3774caedc54c49f730efdcba624f09b271db2049f70c81c3c2243b302d584ab7d5492cca556314d757b803281d79ee79429423ac949348b61887d03fa931c86ced0c9e73dd6b2a267568f6104f4bb3b9d484332c11eb8888c348594d375e0f729afa49d7dbf1c68c8dbac1f8d480219f3fc71899b520e5e6b4c146d4f2ff0c4b3d429d32c3b8f2c0c3c78f2086b9ee6d398c58925cec022b5212c7de89659ce4fcc30a8ccc975b5b3dc97ba5d5d8e561fd551364bd9257d95a3e3a9f0143b04ff2eab22bddcb51657adc7c7d4e56e3126d2ab06a60e599c5e59d69c9918794f47efddb2192a7d8582fc557a598bbceaf66a0c5d12777ca77309d2b00439199b3059db71ce131999c60d9cff8f3e88818d9945b974398eaa5d50e0abc3b8cd0443275618f95531a3c027477189a2384f2d13f5ce8807700e55bcb95455e0d27d76bfa8d8e8ec6cf3e7278fdb1273dc8d8ad21a9c458f287cb433b20fde8a290f76a9acbdcccc874638d5ca54c6d803134851652b044dd017c78edae092ce69466ab26662f78e637696b8dfc2a7ef48193d453d8b75bae4aac49f19e154a713caf132cec4f57e3ed10c9f2fd58af921861113ec17a746bfbf1f3f774b8d1e6ce1202e5dbf7b40da8aea241b27222ec058caef743cd0a101ef19218cc455be99e255100ff05cd986c7b7cf30dba960194e84053e81b46f996b23ec8e020fdd7079669a0d48f35ac1a690ca0594681850a8c79b66c59565c515ddcbea9a81c0563bd0ab506ec714ab0b533bce89af52ff34ebb99b72e2786f238ebb09f064e1df4e90fc83daf3df0cf6f92cfcc914173836aaf0aee96438fc2ae9b96dbc3dc4d2a8fd9aa190267b3132dea25c4610e162bd4a5be5e01b09f6c924190b2fc8c12ce3a82f26ed81bc08dc90730b3cf758aa3e37691b4c6b9e4fd932590ffb8c238d46b834d83f644b5f7131558903ff95e0d3204f65e1af49066445b4f0220eff20e7a6e99203bf4e304aa2c39a875f24d1cc821d2425f87192052bb60588d716b84ebd9194908febcd04bc9424dfb30369f9db495ec2d9edb3d47409bb7d4a62d28f4a4cf9a8831f1f74c0e902a1db8a44b779095ca77a45998b4049855304b28e49ac7a2886a799223cb9cf40c511a4d3d588806fe0756bb5af2be1b931ada8571fd6546d2b41fb1ef962903b15134b703fa95a805306e3d01c1c319d4a0f83269f867da393692a435cb3dc953e8650655242cf31093d8f4be87958c2b594046f7d12d11912dfa14db6fd0d088abbe9dd75c0ca507c9105f7a86a97aae615bcc6c84298a14248bac899a2822572db2e38d2e6ee38a6f5c0d3713cf867147c95c5f34a2d0b7f196a66d50af05b3ff302fc3ce597ace5e0adc1da6c2d533b8bdc29f1ac525baccdc02b4dbc4cad0acf8f7878f82a89e7488327f6d5f2b5a5dab8c399814706bd9c426d1ece27248fd79a3eec5365b2be178c388a227bda6167ed987d58d3acad74b26607a4b7ba9d6ed4bd23a31e18e2adeb78efe953ba3dc063850eab4bf3d46044e0f4ebc7a82cbbfb5b228bbd6aafa569e7e67269d2c9014cee587752224790266b932e4883d2bd98bf3a4a8b3398d2fb14ad89d5d04f6a33ee3481530d6d461d0d07a5e2898629f5cb763b88e476af66ff75feb9864a332340667dacb6224a081d3cc3c02de563d9ff35cd65e6865f8a77355f7c36a918f6a58559a0c91b9da6da12011b36ac68626dd31356c75666ede873af1c6e7897b7f57dab53eaf051f8ef9bca92efe5f9e3ca4b577636962196ea2f031a315b11a1071dc9f5044a18bf6c80d8d8400967430b6203871e4af5300dc63f74478857b9ba80d65e776f67f2f5255f670acc83808940cd95705dd26b5fdb2e179c5d418ef1373b5f7e752aea9157835d1514efadfcd738052dc057c1908a79ad263b7feea99a9ad251fb9020af15b874efa676d22beca62dfc121e9036d91ae6b396f0735da668eb01ce1d22bad59abed0f46059ab45ec5a1e63ba9466a24e7adb6850530d267d1dd3d95d555ab14236ea767301dbac97ed6386ee5beb6870ad526f7d5fb56fdac110cbfd37007a0581712be882d4e2c6b415cf5c33440f839d3baabdb9cba11f820603564df11742dfcc163e7b5af5ec43f59716c45a0fb3a9311f5242f3dc1a3409b7fdbc8d7e3e93fcecce90669317dcf677a4963f5b04278d1632a7bdc6699ad6dcd57c57a1b690264095e0940e7bed6b0d813a43a47bf3b1b63c0e2d257a36f01b7ea460f46c7ba60766a715256ef4dcfb01606dc7a7ebfc992af26a0414a2e7ee896a4b69fbd3d4ff2a8ead9d49266bf3ec28c7435cb7b6cf494777db2dd1dabd31115d70eeaa3e6d6de732d666d788eade0ed4cde8b2b3e34f3952307a76a0ae473f5345cfff67e58e7ea6ba6bbc1a3dd1b32ba23afa996a93ec28c7435cb7b6cf49e5ed547b775c37b7ec998ba273fbfbb4b1dbb4ba277ea6fa2f11680b6d')
import re
from . import evidence34 as ev
MARKERS=('при ','если ','только при ','лишь при ','при условии ','при наличии ','в случае ','за исключением ','кроме ')
START=r'(?:(?:только |лишь )?если|только при|лишь при|при условии|при наличии|в случае|за исключением|кроме|при(?= [а-я]{3,}(?:ии|ке|ости|тии)\b))'
AVOID=r'\b(?:не только|вряд ли|наверное|вероятно|возможно|предположительно|может быть|если бы|мог бы|по-видимому)\b'
def norm(text):
    return ' '.join(text.casefold().replace('ё','е').strip(' .;!?\r\n\t').split())
def form(s):
    if '?' in s:return None
    x=norm(s)
    if not x or _rx66[0].search(x):return None
    return x
def contents(s):
    return set(ev.roots(s))
def verbal(s,addition=False):
    # Productive past forms, without interpreting every noun in -ели as an action.
    if addition and _rx66[1].fullmatch(s):return False
    prefix=r'(?:в|во|взо|вы|до|за|из|на|над|о|об|обо|от|ото|пере|по|под|подо|при|про|раз|разо|с|со|у)?'
    if _rx66[2].search(s):return True
    if _rx66[3].search(s):return True
    if not addition and _rx66[4].search(s):return True
    return bool(_rx66[5].search(s))
def restricted(conditioned):
    # Only an isolated leading or trailing condition, never an interior deletion.
    x=form(conditioned)
    if not x or x.count(',')>1:return None
    m=_rx66[6].fullmatch(x)
    if m:
        marker,clause,main=m.groups()
    else:
        m=_rx66[7].fullmatch(x)
        if not m:return None
        main,comma,marker,clause=m.groups()
        if marker=='если' and not comma:return None
    if marker=='при' and len(clause.split())<2:return None
    if not contents(clause) or len(main.split())<2 or not verbal(main):return None
    if any(x in main for x in MARKERS) or _rx66[8].search(clause):return None
    return main
META=r'\b(?:(?:данны[ех]|сведени[яй]|информаци[яию]|подтверждени[яй]|подробност[ие]й?)\b.{0,80}?\b(?:нет|отсутствуют|отсутствует|не найден[ыо]?)|не (?:сообщается|упоминается|сказано|говорится|указано|подтверждено)|нет (?:данных|информации|сведений)|неизвестно|недостаточно сведений|сомнительно|по неподтвержденным данным)\b'
RISK=r'\b(?:если|или|либо|не|нет|и|как|хотя|лишь|только|кажд\w*|все\w*|ни|нигде|никто|никому|ничто|никог\w+|ничег\w+|никак\w*|ничь\w*|до|после|раньше|позже|между|вместо|потому|чем|против|больше|меньше|без|из|по|при|над|в|во|на|со?|о|от|к|у|для|за)\b'
def uncertain(phrase):
    return not form(phrase) or bool(_rx66[9].search(norm(phrase)))
def shared_subject(s,body):
    match=_rx66[10].match(s)
    if not match:return None
    first,tail=match.groups()
    if not any(x.split()[0]==first for x in body if x):return None
    return tail
def same_claim(s,t):
    # Allow movement of the last argument, never a bag-of-words permutation.
    if s==t:return True
    if max(len(s),len(t))>340 or _rx66[11].search(s + ' ' + t):return False
    if not all(_rx66[12].fullmatch(p)for p in (s,t)):return False
    a=s.split();b=t.split()
    if len(a)==len(b) and len(a)>=4:
        for u,v in ((a,b),(b,a)):
            if u[1:]==v[:-1] and u[0]==v[-1] and _rx66[13].search(u[0]):
                if _rx66[14].fullmatch(v[1]) and len(set(a))==len(a):return True
    if len(a)==len(b) and 3<=len(a)<=5:
        for active,passive in ((a,b),(b,a)):
            if passive[0]!=active[-1] or not _rx66[15].fullmatch(passive[1]):continue
            verb=active[-2];stem=_rx66[16].sub('',verb)
            if stem==verb or stem!=_rx66[17].sub('',passive[1]):continue
            def actor(base,instr):
                return len(base)>=3 and (base.endswith('а') and instr==base[:-1]+'ой' or
                    base.endswith('я') and instr==base[:-1]+'ей' or
                    base[-1] not in 'аеёиоуыэюя' and instr==base+'ом')
            if all(actor(x,y)for x,y in zip(active[:-2],passive[2:],strict=True)):return True
    return False
def scope(text,docs):
    t=form(text)
    hit=_rx66[18].search(text)
    if not hit or not t:return None
    before,after=t.split(norm(hit[0]),1) if t.count(norm(hit[0]))==1 else ('','')
    if not before and not after:return None
    if len(t.split())<4 or not verbal(t):return None
    eligible=[]
    for phrase in docs:
        if before and not phrase.startswith(before):continue
        if after and not phrase.endswith(after):continue
        restrict=phrase[len(before):len(phrase)-len(after)]
        if _rx66[19].fullmatch(restrict):
            eligible.append(phrase)
    if len(set(eligible))==1:return hit.span()
    return None
def evaluate(answer,document,direct):
    if not 0<len(answer)<=2500 or not 0<len(document)<=24000:return direct
    if answer.strip()==document.strip():return []
    left=ev.claims(answer)
    right=ev.claims(document)
    if not left or not right or len(left)*len(right)>4096:return direct
    if any(uncertain(s)for _,_,s in left):return direct
    valid={x for _,_,s in right if (x:=form(s)) and not uncertain(s)}
    if all(form(t) in valid for _,_,t in left):return []
    if __package__ and __package__.startswith('spanver'):
        from . import facts65
    else:
        from clauses import facts65
    probe=facts65.prepare(document)
    verified=probe(answer)
    if verified is not None:return wrap(verified,0)
    if probe(answer,True):return direct
    levels={}
    for _,_,phrase in right:
        key=restricted(phrase)
        if key and form(phrase) in valid:levels.setdefault(key,set()).add(form(phrase))
    for _,_,stmt in left:
        x=form(stmt)
        if not x or len(x.split())<2 or not verbal(x) or x in valid:continue
        if _rx66[20].search(x):continue
        for y in valid:
            if not y.startswith('при ') or not y.endswith(' '+x):continue
            lead=y[:-len(x)-1]
            if (_rx66[21].fullmatch(lead)
                and not _rx66[22].search(lead)
                and contents(lead.split(' ',2)[-1])):
                levels.setdefault(x,set()).add(y)
    support=0
    tags=[]
    unresolved=[]
    for l,r,t in left:
        x=form(t)
        if x in valid or any(same_claim(x,y) for y in valid):
            support+=1
            continue
        if x in levels:
            if len(levels[x])!=1:return direct
            tags.append(ev.span(l,r,.90,'omission'))
            continue
        area=scope(t,valid)
        if area:
            tags.append(ev.span(l+area[0],l+area[1]-1,.95,'scope'))
            continue
        changes=None if len(left)==1 else probe(t)
        if changes is not None:
            if not changes:support+=1
            tags.extend(wrap(changes,l))
            continue
        if ev.same_quantity(t,document):
            support+=1
            continue
        unresolved.append((l,r,t,x))
    if unresolved:
        if not support or len(left)<2:return direct
        bag=contents(document)
        for l,r,t,x in unresolved:
            if ev.NOTICE.search(t) or any(m in x for m in MARKERS) or _rx66[23].search(x):return direct
            probe=shared_subject(x,valid) or x
            roots=contents(probe)
            if len(roots)<2 or not verbal(probe,addition=True) or bag&roots:return direct
            tags.append(ev.span(l,r,.90,'unsupported_addition'))
    return sorted(tags,key=lambda v:v['start'])
def wrap(values,offset):
    return [ev.span(l+offset,r+offset,.95,t)for l,r,t in values]
def after_direct(spans,answer,document):
    return evaluate(answer,document,spans)
def decide(answer,document,direct):
    return evaluate(answer,document,direct)
