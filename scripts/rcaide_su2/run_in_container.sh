#!/bin/sh
# Runs inside the container. Project files are read-only; only /out can be written.
python /tutorials/Simulation_Turbojet_Supersonic_Aircraft_4500nmi_Mission/Concorde.py > /out/A_tutorial_log.txt 2>&1
echo "exit code $?" >> /out/A_tutorial_log.txt
python /study/scripts/rcaide_su2/run_first_test.py /study/config/first_test.json /tutorials/Simulation_Turbojet_Supersonic_Aircraft_4500nmi_Mission/Concorde.py /out > /out/BK_log.txt 2>&1
echo "exit code $?" >> /out/BK_log.txt
