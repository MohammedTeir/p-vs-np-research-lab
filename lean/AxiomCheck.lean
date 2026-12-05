import PnP
-- CI greps this output: only the standard axioms may appear, never `sorryAx`.
#print axioms PnP.check_sound
#print axioms PnP.checkFast_sound
#print axioms PnP.search_correct
#print axioms PnP.solve_unsat_sound
#print axioms PnP.solve_sat_sound
