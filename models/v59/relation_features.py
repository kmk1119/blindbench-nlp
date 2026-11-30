"""Frame-independent relation features (v16).

Describes WHO owns a candidate (the applicant, a third party, nobody named) and WHAT the sentence says
about it (education, identity, alias, source/event reference), using word classes instead of the
sentence surface. Standard library only; uses nothing but the document text."""
import re

CLASSES = {
    'self': r'(?<![가-힣])(?:제가|제(?=\s)|저는|저의|저를|저에게|저와|저도|저(?=입니다|였|이고)|우리|본인|지원자|필자)',
    'consume': (r'읽|참고|검토|인용|정리|들은|들었|찾은|찾았|내려받|사용|활용|소개받|접한|접했|살펴|조사|분석|비교|'
                r'관람|참관|참석|참가|수강'),
    'author': r'작성|쓴|썼|보낸|보냈|남긴|남겼|적은|적었|기재|기록|제출|서명|맡은|책임',
    'role': (r'교수|기자|저자|작가|연구자|강연자|강사|발표자|해설|평론가|음악가|사진가|주인공|인물|화자|동료|친구|팀원|'
             r'선배|후배|동생|형님|누나|언니|오빠|아버지|어머니|부모|멘토|박사(?!\s*(?:과정|학위))|위원|대표|팀장|옮긴이|번역가|편집자|'
             r'심사|대상자|대상인|동명이인|타인|외부|다른\s*사람|상사|지인|이웃|선생|감독|배우|시인|학자|전문가|담당'),
    'media': (r'기사|논문|소설|작품|서평|인터뷰|다큐|자료집|참고\s*문헌|교재|도서|번역서|약력|프로필|강연|평론|저서|책|'
              r'문헌|방송|영상|칼럼|기록'),
    'edu': (r'졸업|재학|입학|편입|학위|학사|석사|박사\s*과정|학부|학적|학력|전공|모교|출신|동문|공부|다니|다닌|다녔|'
            r'학생|졸업장|증명서|학생증|이력서|학년|과정|대학원|수료|박사\s*학위'),
    'ref': (r'주최|주관|개최|열린|열렸|배포|제공|발행|발간|펴냈|펴낸|제작|만든|만들|운영|공개|출처|기관|연구팀|연구진|'
            r'연구실|연구소|출판부|데이터|자료|강의|강좌|세미나|학회|학술|대회|보고서|공지|저장소|소속|재직|강당|장소|'
            r'행사|워크숍|설명회|부설|사이트|교수진|후원|협력|공동'),
    'ident': r'이름|성명|본명|서명|작성자|제출자|성명란|명찰|명의|작성란|신청서|지원서|명단',
    'alias': r'별명|필명|별칭|활동명|닉네임|호칭|약칭|약자|줄여|줄인|부르|부릅|불렀|불리|불립|불렸',
    'neg': r'아니|아닌|아닙|않|없|무관|다른|별개|달리',
    'intro': r'안녕|소개|지원합니다|지원하게|인사',
}
COMPILED = {name: re.compile(pattern) for name, pattern in CLASSES.items()}
ORDER = ('self', 'role', 'media', 'edu', 'ref', 'ident', 'alias', 'neg', 'intro', 'consume', 'author')
CLAUSE = re.compile(r'[,;]|지만|으나|반면|는데')
JOSA = tuple((name, re.compile(pattern)) for name, pattern in (
    ('cop', r'(?:입니다|이었습니다|였습니다|이었|였|이고|이며|이지만|지만(?=\s))'),
    ('quote_call', r'(?:이라고|라고)'),
    ('quote_name', r'(?:이라는|라는)'),
    ('poss', r'의(?=\s)'),
    ('at', r'(?:에서의|에서|에게|에(?=\s))'),
    ('obj', r'[을를](?=[\s,])'),
    ('subj', r'[이가](?=[\s,])'),
    ('topic', r'[은는](?=[\s,])'),
    ('inst', r'(?:으로|로)(?=[\s,])'),
    ('and', r'(?:와|과|및|도)(?=[\s,])'),
    ('close', r'[”"」’\']'),
    ('end', r'[.!?]|$'),
))
SELF_FORMS = (
    ('poss', re.compile(r'(?<![가-힣])(?:제(?=\s)|저의|우리|본인의|지원자(?=\s|의))')),
    ('agent', re.compile(r'(?<![가-힣])(?:제가|저는|저도|본인은|필자는)')),
    ('object', re.compile(r'(?<![가-힣])(?:저를|저에게|저와)')),
)
STRIP = re.compile(r'(?:입니다|이었습니다|였습니다|습니다|에서는|에서|에는|에게|으로|이라고|라고|이라는|라는|'
                   r'[은는이가을를의에로도와과])$')
# Feature groups, switchable for ablation during development.
FLAGS = {'sent', 'topics', 'stems', 'pred', 'forms'}


def word_class(word):
    for name in ORDER:
        if COMPILED[name].search(word):
            return name
    return 'plain' if word else 'none'


def last_match(pattern, text):
    found = None
    for found in pattern.finditer(text):
        pass
    return found


def stem(word):
    word = word.strip(' ,“”"「」‘’\'.')
    return STRIP.sub('', word) or word


def relation_features(text, candidate, candidates, lexicon=None):
    a, b, kind = candidate
    starts = [m.end() for m in re.finditer(r'[.!?\n]', text[:a])]
    lo = starts[-1] if starts else 0
    stop = re.search(r'[.!?\n]', text[b:])
    hi = b + stop.start() if stop else len(text)
    left, right = text[lo:a], text[b:hi]
    surface = text[a:b]
    f = {}
    k = 'rel:' + kind + ':'

    def mark(name, value=1.0):
        f[k + name] = value

    lexicon = lexicon or {}
    common = lexicon.get('COMMON', ())
    mark('bias')
    # A. word classes around the candidate: sentence-wide (weak) and in the nearest clause.
    clause_left = CLAUSE.split(left)[-1]
    clause_right = CLAUSE.split(right)[0]
    present = {}
    for name in ORDER:
        pattern = COMPILED[name]
        in_left, in_right = bool(pattern.search(left)), bool(pattern.search(right))
        present[name] = in_left or in_right
        if 'sent' in FLAGS:
            if in_left: mark('L:' + name)
            if in_right: mark('R:' + name)
        if pattern.search(clause_left): mark('CL:' + name)
        if pattern.search(clause_right): mark('CR:' + name)
    # B. head noun: the word right before the candidate.
    before = left.rstrip(' “"「‘\'')
    words = before.split()
    prev_word = words[-1] if words else ''
    prev = word_class(prev_word)
    prev2 = word_class(words[-2]) if len(words) > 1 else 'none'
    mark('prev=' + prev)
    mark('prev2=' + prev2 + '>' + prev)
    if 'stems' in FLAGS: mark('prev_stem=' + stem(prev_word)[-3:])
    # C. particle after the candidate, the following word, and the clause-final predicate.
    josa, rest = 'space', right
    for name, pattern in JOSA:
        m = pattern.match(right)
        if m:
            josa, rest = name, right[m.end():]
            break
    after = CLAUSE.split(rest)[0].split()
    nxt = word_class(after[0]) if after else 'none'
    final = after[-1] if after else ''
    pred = ('cop' if josa == 'cop' else word_class(final)) if 'pred' in FLAGS else 'x'
    mark('josa=' + josa)
    mark('next=' + nxt)
    mark('pred=' + pred)
    if 'stems' in FLAGS: mark('pred_stem=' + stem(final)[:2])
    mark('josa+next=' + josa + '>' + nxt)
    mark('josa+pred=' + josa + '>' + pred)
    mark('prev+josa=' + prev + '>' + josa)
    mark('prev+pred=' + prev + '>' + pred)
    # D. nearest owner on the left: the applicant (possessor / agent / object), a third party, or nobody.
    owners = []
    for form, pattern in SELF_FORMS:
        m = last_match(pattern, left)
        if m:
            verb = left[m.end():].split()
            owners.append((m.start(), 'self_' + form, word_class(verb[0]) if verb else 'none'))
    for m in COMPILED['role'].finditer(left):
        tail = left[m.end():]
        # "친구들과", "동료에게" name company or audience, not the owner of what follows.
        if re.match(r'(?:들)?(?:과|와|에게|한테)(?=\s)', tail):
            continue
        # "제 ... 발표자 성명은": a field label on the applicant's own record, not a third party.
        if re.match(r'\s*(?:이름|성명)', tail) and SELF_FORMS[0][1].search(left[:m.start()]):
            continue
        owners.append((m.start(), 'other', 'none'))
    for x, y, t in candidates:
        if t == 'PERSON' and lo <= x and y <= a and (x, y) != (a, b):
            name = text[x:y]
            # Ordinary words that merely look like a name ("이름에", "정리한") are not people.
            if word_class(name) != 'plain' or name in common:
                continue
            if re.match(r'(?:의|은\s|는\s|이\s|가\s| (?:교수|기자|박사|작가|선배|위원))', text[y:y + 3]):
                owners.append((x - lo, 'other', 'none'))
    if 'forms' not in FLAGS:
        owners = [(p, 'self' if o.startswith('self') else o, 'none') for p, o, _ in owners]
    if owners:
        position, owner, act = max(owners)
        gap = len(left[position:].split())
        near = 'adjacent' if gap <= 2 else 'clause' if position >= len(left) - len(clause_left) else 'far'
        first = min(owners)[1]
    else:
        owner, act, near, first = 'none', 'none', 'none', 'none'
    after_owner = ('self' if COMPILED['self'].search(right) else
                   'other' if COMPILED['role'].search(right) else 'none')
    mark('owner=' + owner)
    mark('owner=' + owner + '&near=' + near)
    mark('owner=' + owner + '&act=' + act)
    mark('first_owner=' + first + '>' + owner)
    mark('owner_after=' + after_owner)
    # E. owner crossed with the head noun, the particle, the predicate and the sentence topic.
    for name, value in (('prev', prev), ('pred', pred), ('josa', josa), ('next', nxt), ('after', after_owner)):
        mark('owner=' + owner + '&' + name + '=' + value)
    mark('owner=' + owner + '&act=' + act + '&prev=' + prev)
    mark('owner=' + owner + '&prev=' + prev + '&pred=' + pred)
    mark('owner_after=' + after_owner + '&pred=' + pred)
    if 'topics' in FLAGS:
        topics = [name for name in ('edu', 'ref', 'ident', 'alias', 'media', 'neg') if present[name]] or ['plain']
        for topic in topics:
            mark('owner=' + owner + '&' + topic)
            mark('owner_after=' + after_owner + '&' + topic)
        if present['edu'] and present['ref']: mark('edu+ref&owner=' + owner)
        if present['edu'] and not present['ref']: mark('edu_only&owner=' + owner)
        if present['ref'] and not present['edu']: mark('ref_only&owner=' + owner)
    if COMPILED['neg'].search(clause_left) or COMPILED['neg'].search(clause_right):
        mark('negated&owner=' + owner)
    # F. quotation: who is speaking is decided outside the quote.
    opens = list(re.finditer('[“"「]', left))
    closes = list(re.finditer('[”"」]', right))
    if opens and closes and len(opens) % 2 == 1:
        outside = left[:opens[-1].start()] + ' ' + right[closes[0].end():]
        speaker = 'other' if COMPILED['role'].search(outside) or COMPILED['media'].search(outside) else 'none'
        if COMPILED['self'].search(outside):
            speaker = 'self' if speaker == 'none' else 'self+other'
        mark('quoted')
        mark('quoted&speaker=' + speaker)
        mark('quoted&speaker=' + speaker + '&author=' + str(bool(COMPILED['author'].search(outside))))
    # G. shape and training vocabulary.
    same_kind = sum(1 for x, y, t in candidates if t == kind and lo <= x and y <= hi)
    mark('same_kind_in_sentence=' + str(min(same_kind, 3)))
    if not before.strip(): mark('sentence_initial')
    if (kind == 'SCHOOL' and not re.search(r'(?:대학교|대학|기술원)$', surface)) or (kind == 'PERSON' and b - a <= 2):
        mark('short')
    # A surface seen in training only as an ordinary word. Known and unseen names are treated alike,
    # so a new name is not penalised for being new.
    if surface in common and surface not in lexicon.get(kind, ()):
        mark('vocab=common')
    # v21: does the candidate's given-name part (or a 2-character alias) match a given name seen in training?
    # Names are built from a small pool of given names, while name-like ordinary words (최종적, 마지막, 이상으)
    # almost never end in one, including words never seen in training.
    given = lexicon.get('GIVEN')
    if kind == 'PERSON' and given is not None:
        part = surface[1:] if b - a == 3 else surface if b - a == 2 else None
        if part is not None:
            mark(('given=' if b - a == 3 else 'alias=') + ('known' if part in given else 'unknown'))
    return f
