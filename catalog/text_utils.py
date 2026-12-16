"""Layout helpers for question text with KaTeX math and image markers."""
import re

IMG_RE = re.compile(r'\[\[img:[^\]]+\]\]')


def normalize_math_layout(text):
    """Keep display formulas and images on their own line, join the rest of the lines.

    The site shows question text with `white-space: pre-line`, so a stray newline
    inside a sentence becomes a broken line. Display blocks and images must stay
    separated, everything else becomes one flowing paragraph.
    """
    if not text:
        return ''

    text = text.replace('\r\n', '\n').replace('\r', '\n')
    parts = re.split(r'(\$\$)', text)
    out = []
    for i, part in enumerate(parts):
        if part == '$$':
            out.append(part)
        elif i % 2 == 1:  # inside a display formula
            out.append(re.sub(r'[ \t]*\n[ \t]*', ' ', part))
        else:
            out.append(part)
    text = ''.join(out)

    # keep paragraph breaks, join the stray line breaks inside a sentence
    text = re.sub(r'[ \t]*\n[ \t]*', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'(?<!\n)\n(?!\n)', ' ', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)

    # display formula on its own block
    text = re.sub(r'\$\$(.+?)\$\$',
                  lambda m: '\n\n$$' + m.group(1).strip() + '$$\n\n',
                  text, flags=re.S)
    # image marker on its own line
    text = IMG_RE.sub(lambda m: '\n' + m.group(0) + '\n', text)

    text = re.sub(r' *\n *', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()
