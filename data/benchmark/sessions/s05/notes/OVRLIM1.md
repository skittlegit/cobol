# OVRLIM1

2000-VALIDATE-LIMIT is never PERFORMed, so WS-VALID stays 'N' and no transaction is ever posted. Lines 30 and 48 cannot be reached. Because never posting can never breach the limit, the program conforms to the rule. It is still functionally broken: transactions within the limit, or with consent, are never posted either.
