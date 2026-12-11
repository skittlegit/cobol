# OVRLIM1

I claimed `breaks` because PIC 9(7) has no decimals: a balance of 5000.50 against a 5000.00 limit would compare as equal and post. The bench refuses inputs with decimals ("WS-PROJECTED-BAL holds 0 decimals"), so this case can't be run. On whole-rupee inputs the program blocks every over-limit balance that has no consent, and `prove` found nothing. The claim was wrong for what the bench can test. The paise truncation is still a real design risk if the program is ever fed amounts with paise.
