# OVRLIM1

- 2000-VALIDATE-LIMIT (line 42) checks consent only when the balance is NOT over the limit: inverted. Over-limit transactions always stay valid and are posted.
- Proven: projected 1, limit 0, no consent -> posted. Also 5001/5000 and 9999999/0 post.
- Within-limit transactions without consent are rejected (stricter than needed, allowed).
- Fields are integer 9(7): amounts with paise cannot be represented.
- Runs used: 4.
