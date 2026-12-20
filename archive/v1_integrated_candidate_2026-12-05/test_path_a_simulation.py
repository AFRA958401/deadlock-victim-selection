import simulation as s; r=s.run("Path A",20,3,0.2,42); print(r); assert r["completed"]+r["terminated"]+r["unfinished"]==20; print("PATH A SIMULATION PASSED")
