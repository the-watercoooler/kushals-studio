"""Templates made from trip carousels, so each one can be reused.

Added 7 Dec 2026. First one: "Reviews from the locals" (More 21): animals leave star reviews of the places.
"""
from carousel_templates import RC, SHADE, FULL, W, H
from carousel_templates_pro import T, tx, ELL, SERIF, SERIF_I, SANS, SANS_SB, SYM, WHITE, INK

TEMPLATES = []
add = TEMPLATES.append

# ------------------------------------------------------------------ Reviews from the locals
GOLD, AVATAR, NIGHT = (230, 160, 0), (215, 220, 228), (14, 14, 16)
REVIEW_FIELDS = [('init', 'Initial', 'C'), ('who', 'Who and where', 'Cat, Lungern'), ('stars', 'Stars', '★★★★★'),
                 ('quote', 'Review', '"Roses, sun, a stranger who pets me. Five stars."')]


def review_card(y=90):
    """The review card. Its pieces share the group 'card': dragging the card's background moves all of them."""
    return [dict(e, g='card') for e in [RC(90, y, 900, 330, (255, 255, 255, 244), radius=30, shadow=90),
            ELL(130, y + 40, 100, 100, fill=AVATAR),
            tx('init', 180, y + 90, SANS_SB, 52, INK, anchor='mm'),
            tx('who', 260, y + 58, SANS_SB, 40, INK, anchor='lt', fit=690),
            tx('stars', 260, y + 112, SYM, 40, GOLD, anchor='lt'),
            tx('quote', 130, y + 180, SANS, 37, INK, anchor='lt', wrap=820, lh=1.32)]]


add(T('t_local_reviews', 'Reviews from the locals', 'Fun & story',
      'The animals you met leave star reviews of the place: a review card on each photo, a cover with the worst review, '
      'and a closing question.',
      'Your trip · More 21', ('natural', 0.0),
      {'cover': dict(label='Cover', photos=['Photo'], bg=None,
                     fields=REVIEW_FIELDS + [('title', 'Title', 'Reviews from the locals')],
                     els=[FULL(0), SHADE(1000, 350, 0, 170)] + review_card(140) +
                         [tx('title', 540, 1180, SERIF, 80, WHITE, anchor='mm', shadow=120, fit=980)]),
       'review': dict(label='Review', photos=['Photo'], bg=None, fields=REVIEW_FIELDS, els=[FULL(0)] + review_card()),
       'end': dict(label='Last slide', photos=[], bg=NIGHT,
                   fields=[('title', 'Question', 'Which local'), ('sub', 'Second line', 'do you trust?'),
                           ('small', 'Small line', 'SEND THIS TO YOUR PET PERSON')],
                   els=[tx('title', 540, 640, SERIF, 84, WHITE, anchor='mm'),
                        tx('sub', 540, 740, SERIF_I, 60, (232, 180, 90), anchor='mm'),
                        tx('small', 540, 860, SANS, 22, (165, 165, 165), anchor='mm', track=6)])},
      [('cover', {'init': 'G', 'who': 'Gull, local resident', 'stars': '★☆☆☆☆',
                  'quote': '"Too many tourists. Nobody shares their croissant. The water is fine."'}),
       ('review', {}),
       ('review', {'init': 'C', 'who': 'Cow, Mürren', 'stars': '★★★★☆', 'quote': '"Great view. Grass could be greener. Tourists stare."'}),
       ('review', {'init': 'S', 'who': 'Swan, Basel', 'stars': '★★☆☆☆', 'quote': '"Nobody brought bread. I left."'}),
       'end']))
