% TODO Task 6: implement production-job assignment.

% Derive available machines.
available(M) :- machine(M), machine_state(M,idle).

% Derive ready production jobs.
ready_job(J) :- job(J), job_state(J,waiting), next_op(J,_).

% Derive suitable job-machine pairs using capable/2.
suitable(J,M) :- available(M), ready_job(J), next_op(J,O), capable(M,O).

% Add a choice rule for alternative assignments.


% Add integrity constraints:
% - one machine per job;
% - one job per machine;
% - only suitable and available machines may be selected.

% Optional: optimize the number or quality of assignments.

#show available/1.
#show ready_job/1.
#show suitable/2.
#show assign/2.
