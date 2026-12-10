"""An introductory rotation, checked against Mastronarde's Berkeley tables."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Table:
    title: str
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Paradigm:
    slug: str
    lemma: str
    gloss: str
    kind: str
    pattern: str
    collection: str
    tables: tuple[Table, ...]


NUMBERS = ("Singular", "Plural")
GENDERS = ("Masculine", "Feminine", "Neuter")
CASES = ("Nominative", "Genitive", "Dative", "Accusative", "Vocative")
PERSONS = ("First person", "Second person", "Third person")

BERKELEY_PAGES = {
    "Nouns": "", "Adjectives": "2", "Pronouns": "3",
    "Verbs1": "4", "Verbs2": "5", "Verbs3": "6",
}


def table(title, columns, labels, forms):
    values = [tuple(line.split()) for line in forms.strip().splitlines()]
    assert all(len(row) == len(columns) for row in values), title
    rows = tuple((label, *row) for label, row in zip(labels, values, strict=True))
    return Table(title, columns, rows)


def noun(slug, lemma, gloss, pattern, forms):
    return Paradigm(slug, lemma, gloss, "Noun", pattern, "Nouns", (
        table("Case", NUMBERS, CASES, forms),
    ))


def verb(slug, lemma, gloss, pattern, collection, forms):
    return Paradigm(slug, lemma, gloss, "Verb", pattern, collection, (
        table("Person", NUMBERS, PERSONS, forms),
    ))


def gendered(slug, lemma, gloss, kind, pattern, forms, vocative=False):
    extra = int(vocative)
    labels = (
        CASES[:4 + extra],
        (("Nom. / Voc.", *CASES[1:4]) if vocative else CASES[:4]),
    )
    tables = tuple(table(number, GENDERS, cases, group) for number, cases, group in
                   zip(NUMBERS, labels, forms.strip().split("\n\n"), strict=True))
    return Paradigm(slug, lemma, gloss, kind, pattern, kind + "s", tables)


PARADIGMS = (
    noun("anthropos", "ἄνθρωπος", "person, human being", "Second declension · masculine", """
        ἄνθρωπος      ἄνθρωποι
        ἀνθρώπου      ἀνθρώπων
        ἀνθρώπῳ       ἀνθρώποις
        ἄνθρωπον      ἀνθρώπους
        ἄνθρωπε       ἄνθρωποι
    """),
    verb("bouleuo-present", "βουλεύω", "plan, deliberate", "Present active indicative", "Verbs1", """
        βουλεύω       βουλεύομεν
        βουλεύεις     βουλεύετε
        βουλεύει      βουλεύουσῐ(ν)
    """),
    gendered("agathos", "ἀγαθός", "good", "Adjective", "First and second declension", """
        ἀγαθός    ἀγαθή    ἀγαθόν
        ἀγαθοῦ    ἀγαθῆς   ἀγαθοῦ
        ἀγαθῷ     ἀγαθῇ    ἀγαθῷ
        ἀγαθόν    ἀγαθήν   ἀγαθόν
        ἀγαθέ     ἀγαθή    ἀγαθόν

        ἀγαθοί    ἀγαθαί   ἀγαθά
        ἀγαθῶν    ἀγαθῶν   ἀγαθῶν
        ἀγαθοῖς   ἀγαθαῖς  ἀγαθοῖς
        ἀγαθούς   ἀγαθάς   ἀγαθά
    """, vocative=True),
    verb("didomi-present", "δίδωμι", "give", "Present active indicative", "Verbs2", """
        δίδωμι        δίδομεν
        δίδως         δίδοτε
        δίδωσι(ν)     διδόᾱσῐ(ν)
    """),
    gendered("hos", "ὅς", "who, which, that", "Pronoun", "Relative pronoun", """
        ὅς     ἥ    ὅ
        οὗ     ἧς   οὗ
        ᾧ      ᾗ    ᾧ
        ὅν     ἥν   ὅ

        οἵ     αἵ   ἅ
        ὧν     ὧν   ὧν
        οἷς    αἷς  οἷς
        οὕς    ἅς   ἅ
    """),
    verb("eimi-present", "εἰμί", "be", "Present indicative", "Verbs3", """
        εἰμί          ἐσμέν
        εἶ            ἐστέ
        ἐστί(ν)       εἰσί(ν)
    """),
    noun("thalatta", "θάλαττᾰ", "sea", "First declension · feminine", """
        θάλαττᾰ       θάλατται
        θαλάττης      θαλαττῶν
        θαλάττῃ       θαλάτταις
        θάλαττᾰν      θαλάττᾱς
        θάλαττᾰ       θάλατται
    """),
    verb("bouleuo-future", "βουλεύω", "plan, deliberate", "Future active indicative", "Verbs1", """
        βουλεύσω      βουλεύσομεν
        βουλεύσεις    βουλεύσετε
        βουλεύσει     βουλεύσουσῐ(ν)
    """),
    gendered("axios", "ἄξιος", "worthy, deserving", "Adjective", "First and second declension", """
        ἄξιος   ἀξίᾱ    ἄξιον
        ἀξίου   ἀξίᾱς   ἀξίου
        ἀξίῳ    ἀξίᾳ    ἀξίῳ
        ἄξιον   ἀξίᾱν   ἄξιον
        ἄξιε    ἀξίᾱ    ἄξιον

        ἄξιοι   ἄξιαι   ἄξιᾰ
        ἀξίων   ἀξίων   ἀξίων
        ἀξίοις  ἀξίαις  ἀξίοις
        ἀξίους  ἀξίᾱς   ἄξιᾰ
    """, vocative=True),
    verb("didomi-aorist", "δίδωμι", "give", "Aorist active indicative", "Verbs2", """
        ἔδωκα         ἔδομεν
        ἔδωκας        ἔδοτε
        ἔδωκε(ν)      ἔδοσαν
    """),
    gendered("ekeinos", "ἐκεῖνος", "that, that one", "Pronoun", "Demonstrative pronoun", """
        ἐκεῖνος   ἐκείνη    ἐκεῖνο
        ἐκείνου   ἐκείνης   ἐκείνου
        ἐκείνῳ    ἐκείνῃ    ἐκείνῳ
        ἐκεῖνον   ἐκείνην   ἐκεῖνο

        ἐκεῖνοι   ἐκεῖναι   ἐκεῖνᾰ
        ἐκείνων   ἐκείνων   ἐκείνων
        ἐκείνοις  ἐκείναις  ἐκείνοις
        ἐκείνους  ἐκείνᾱς   ἐκεῖνᾰ
    """),
    verb("baino-aorist", "βαίνω", "go, step", "Aorist active indicative", "Verbs3", """
        ἔβην          ἔβημεν
        ἔβης          ἔβητε
        ἔβη           ἔβησαν
    """),
)
