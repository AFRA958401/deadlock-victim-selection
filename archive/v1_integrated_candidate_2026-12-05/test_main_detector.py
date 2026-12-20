from simulation import Proc, detect_deadlock, cycle_members

p0 = Proc(0, 0, 1, 1, 1, None, 0, 2, 0)
p1 = Proc(1, 0, 1, 0, 1, None, 0, 2, 0)

p0.state = "wait1"
p0.alloc = {0: 1}

p1.state = "wait1"
p1.alloc = {1: 1}

dead, work = detect_deadlock([p0, p1], [0, 0])
members = cycle_members(dead, work)

assert {p.pid for p in dead} == {0, 1}
assert {p.pid for p in members} == {0, 1}

print("PASS: Both processes detected as deadlocked.")
print("PASS: Both processes identified as cycle members.")

# Test 2: Exclude a blocked process that is not on a cycle
p0 = Proc(0, 0, 1, 0, 1, None, 0, 2, 0)
p1 = Proc(1, 0, 1, 1, 1, None, 0, 2, 0)
p2 = Proc(2, 0, 1, 1, 1, None, 0, 2, 0)

p0.state, p0.alloc = "wait1", {1: 1}
p1.state, p1.alloc = "wait1", {0: 1}
p2.state, p2.alloc = "wait1", {2: 1}

dead, work = detect_deadlock([p0, p1, p2], [0, 0, 0])
members = cycle_members(dead, work)

assert {p.pid for p in dead} == {0, 1, 2}
assert {p.pid for p in members} == {0, 1}

print("PASS: Non-cycle deadlocked process excluded.")

# Test 3: No deadlock when requested resource is available
p3 = Proc(3, 0, 1, 0, 1, None, 0, 2, 0)
p3.state = "wait1"
p3.alloc = {}

dead, work = detect_deadlock([p3], [1, 0])
members = cycle_members(dead, work)

assert dead == []
assert members == []

print("PASS: No false deadlock when resource is available.")

# Test 4: A blocked process can finish when its requested resource is available
p4 = Proc(4, 0, 1, 0, 1, None, 0, 2, 0)
p4.state = "wait1"
p4.alloc = {1: 1}

dead, work = detect_deadlock([p4], [1, 0])

assert dead == []
assert work == [1, 1]

print("PASS: Process can finish and release its held resource.")
