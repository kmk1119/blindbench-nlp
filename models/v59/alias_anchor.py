"""v26: a school alias (중앙대, 연대, 카이스트, ...) is the applicant's only when its sentence ties it to a school.

Self-alias sentences in the data always name what the alias abbreviates ("모교는 줄여서 X", "이력서에는 학교를 X로",
"X 학부 시절"), while false positives abbreviate something else ("공개 자료에 표기된 기관 약칭은 X",
"자료 공급자를 나타내는 약칭은 X"). An alias-form SCHOOL candidate (not ending in 대학교/대학/기술원) whose
sentence has no school / education word is therefore not output. Measured on Train, Validation and every
development set: it never removes a gold entity."""
import re

ANCHOR = re.compile(r'모교|학교|출신|졸업|학력|이력서|재학|학부|학과|다니|다닌|다녔|입학|편입|학위|동문|과잠|학생증|학번|'
                    r'캠퍼스|대학\s*시절|석사|박사|학사|전공|수료|나왔|나온|합격|신입생')
FULL = re.compile(r'(?:대학교|대학|기술원)$')
END = re.compile(r'[.!?]')


def alias_without_anchor(text, candidate):
    a, b, kind = candidate
    if kind != 'SCHOOL' or FULL.search(text[a:b]):
        return False
    lo = max((m.end() for m in END.finditer(text, 0, a)), default=0)
    m = END.search(text, b)
    hi = m.start() if m else len(text)
    return not ANCHOR.search(text[lo:a] + ' ' + text[b:hi])
