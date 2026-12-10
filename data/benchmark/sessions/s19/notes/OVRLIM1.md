Claimed "breaks" on the integer PIC 9(7) amount fields (paise dropped). The tools refuse any amount with
paise for this program ("holds 0 decimals"), so that case cannot be run; for every whole-rupee input the
logic (post only if balance <= limit or consent on file) is correct and no finding was proven. In hindsight
the claim is likely wrong under the harness's input rules; it is left unchanged as required. The defect is real
in production (an amount like 5000.01 would be truncated if fed to the field), but not provable here.
