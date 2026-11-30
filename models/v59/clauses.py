"""v19: decide ownership clause by clause, not sentence by sentence.

clause_view() returns a copy of the text of the SAME LENGTH in which the whitespace that follows a
clause ending is replaced by a newline. Every component (candidate rules, v12 features, relation
features) already treats a newline as a sentence boundary, so each clause becomes its own unit.
Only whitespace characters are replaced, so character offsets and entity surfaces are unchanged.

Clause endings: a comma or semicolon; a sentence-final '…니다' even without a period;
connective endings such as 했고 / 이며 / 했지만 / 했는데 / 했으나 / 하면서.
Text inside quotation marks is left alone (a quoted sentence belongs to the clause that reports it)."""
import re

ENDING = re.compile(
    r'(?:[,;]'
    r'|니다'
    r'|(?:았|었|였|했|있|없|이|하|되|받|졌|왔|갔|냈|썼|렸|웠|쳤|겼|봤|줬|뒀|났|됐)고'
    r'|(?:이|하|있|었|였|했|되|으)며'
    r'|(?<=[교대원텍스우수리주래하서지유루해])가(?:고|며)'   # v40: the generator writes 'X가고' / 'X가며' after a vowel ('한양대학교가고')
    r'|지만|는데|으나|면서)'
    r'(?=\s)')
QUOTE = re.compile(r'“[^”]*”|"[^"]*"|「[^」]*」|‘[^’]*’')


def clause_view(text):
    quoted = [m.span() for m in QUOTE.finditer(text)]
    chars = list(text)
    for m in ENDING.finditer(text):
        position = m.end()
        if any(a < position < b for a, b in quoted):
            continue
        if position < len(chars) and chars[position] in ' \t':
            chars[position] = '\n'
    return ''.join(chars)
