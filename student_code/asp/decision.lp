% Derive available machines.
available(M) :- machine(M), machine_state(M,idle).

% Derive ready production jobs.
ready_job(J) :- job(J), job_state(J,waiting), next_op(J,_).

% Derive suitable job-machine pairs using capable/2.
suitable(J,M) :- available(M), ready_job(J), next_op(J,O), capable(M,O).

% Add a choice rule for alternative assignments.
{ assign(J,M) } :- suitable(J,M).

% Add integrity constraints:
:- assign(J,M1), assign(J,M2), M1 != M2.
:- assign(J1,M), assign(J2,M), J1 != J2.

% Below constraint is not needed since the choice rule already covers it... But here it is anyways!
:- assign(J,M), not suitable(J,M).

% Optional: optimize the number or quality of assignments.
#maximize { 1,J,M : assign(J,M) }.

#show available/1.
#show ready_job/1.
#show suitable/2.
#show assign/2.
