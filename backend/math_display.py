"""Human notation for already identified mathematical expressions, never grading."""
import re


_SIGNED_CONSTANT=re.compile(r'([+\-−])\(\s*([+\-−]?\d+(?:/\d+)?)\s*\)(?!\s*(?:\^|\*\*|[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]))')
_SUPERSCRIPT=str.maketrans('0123456789+-','⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻')


def expression(source):
    """Keep operators/grouping; simplify only signed numeric additive atoms.

    In particular x-(-3) becomes x+3, while x-(-3)^2 keeps the squared
    negative operand. Callers must identify math, rather than pass stories.
    """
    if not isinstance(source,str) or len(source)>16384:return source
    def signed(match):
        outer,number=match.groups();number=number.replace('−','-')
        negative=number.startswith('-')
        magnitude=number.lstrip('+-')
        return ('-' if (outer in ('-','−'))!=negative else '+')+magnitude
    text=_SIGNED_CONSTANT.sub(signed,source.replace('**','^'))
    text=re.sub(r'\^\(([+-]?\d{1,3})\)',lambda m:m[1].translate(_SUPERSCRIPT),text)
    text=re.sub(r'\^([+-]?\d{1,3})(?![\d.])',lambda m:m[1].translate(_SUPERSCRIPT),text)
    text=re.sub(r'(?<=\d)\*(?=[xy(])','',text)
    text=re.sub(r'(?<=\))\*(?=\()','',text)
    return text.replace('*','·').replace('-','−')
