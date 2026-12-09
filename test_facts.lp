machine(m1). machine(m2). machine(m3). machine(m4). machine(m5). machine(m6).
capable(m1,drilling). capable(m2,drilling). capable(m2,milling).
capable(m3,milling). capable(m4,assembly). capable(m5,assembly).
capable(m6,inspection).
machine_state(m1,idle). machine_state(m2,idle). machine_state(m3,idle).
machine_state(m4,idle). machine_state(m5,idle). machine_state(m6,idle).

job(joba1). job_state(joba1,waiting). next_op(joba1,drilling).
job(jobb1). job_state(jobb1,waiting). next_op(jobb1,milling).
job(jobc1). job_state(jobc1,waiting). next_op(jobc1,drilling).
