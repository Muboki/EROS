from heapq import heapify, heappop, heappush


class PrioritizationAndAllocation:
    """
    Holds the incidents and units for one dispatch round.

    I = number of incidents, U = number of units.
    The class keeps one copy of each, so memory is O(I + U).

    other letters used in the costs below: V places, E roads, H hospitals,
    S search start places (unit bases and hospitals) and J jobs (one per unit an incident needs).
    """

    #how urgent each severity is. A bigger number is more urgent.
    SEVERITY_WEIGHT = {"critical": 3, "serious": 2, "moderate": 1}

    #the kind of incident each type of unit can answer.
    SERVES = {"ambulance": "medical", "rescue team": "rescue", "supply van": "supplies"}

    #rules from 2.1 for waiting incidents and missing details.
    AGEING_MINUTES = 20           #every 20 minutes of waiting moves an incident up one level
    DEFAULT_SEVERITY = "serious"  #used until a missing severity is confirmed
    DEFAULT_NEED = "medical"      #used when the report doesn't say what help is needed
    TARGET_CRITICAL_MINUTES = 15  #critical incidents should be reached within 15 minutes

    def __init__(self, places, incidents, fleet, dispatch_minute):
        self.places = places
        self.incidents = list(incidents)
        self.fleet = dict(fleet)
        self.dispatch_minute = dispatch_minute
        self.travel = None  #filled in by build_travel_table

        #look up an incident by its ID.
        self.by_id = {}
        for case in self.incidents:
            self.by_id[case["id"]] = case

        # Pick out the hospitals from the list of places.
        self.hospitals = []
        for place_id, place in places.items():
            role = place[1]
            if role == "hospital":
                self.hospitals.append(place_id)

        self._validate()

    def _validate(self):
        """
        Stop with an error if a record is wrong
        """
        # A missing field (None) is allowed. A wrong value is not.
        for case in self.incidents:
            case_id = case["id"]
            site = case["site"]
            severity = case["severity"]
            need = case["need"]

            if site is not None and site not in self.places:
                raise ValueError(f"{case_id}: unknown site {site}")
            if severity is not None and severity not in self.SEVERITY_WEIGHT:
                raise ValueError(f"{case_id}: unknown severity {severity}")
            if need is not None and need not in self.SERVES.values():
                raise ValueError(f"{case_id}: unknown need {need}")
            if case["arrival"] < 0 or case["arrival"] > self.dispatch_minute:
                raise ValueError(f"{case_id}: arrival must be between minute 0 "
                                 f"and the dispatch minute")

        for unit_id, (unit_type, location) in self.fleet.items():
            if unit_type not in self.SERVES:
                raise ValueError(f"{unit_id}: unknown unit type {unit_type}")
            if location not in self.places:
                raise ValueError(f"{unit_id}: unknown location {location}")

    def travel_times_from(self, graph, start):
        """
        From Dijkstra's, the quickest time from start to every place it can reach.
        NB: places that can't be reached are left out.
        Time O((V + E) log V), space O(V + E).
        """
        quickest = {start: 0}    #best time found so far for each place
        to_visit = [(0, start)]  #heap of minutes and place, the smallest comes out first

        while to_visit:
            minutes_here, place = heappop(to_visit)

            #this means a quicker way to this place was already found.
            if minutes_here > quickest[place]:
                continue

            for neighbour, road_minutes in graph[place]:
                new_time = minutes_here + road_minutes
                old_time = quickest.get(neighbour, float("inf"))
                if new_time < old_time:
                    quickest[neighbour] = new_time
                    heappush(to_visit, (new_time, neighbour))

        return quickest

    def build_travel_table(self, graph):
        """
        minutes from every unit to every incident.
        one search per start place, the unit bases and hospitals.
        Time O(S (V + E) log V + U × I), space O(S × V + U × I).
        """
        #searching start where response units wait and at every hospital.
        start_places = set(self.hospitals)
        for unit_type, location in self.fleet.values():
            start_places.add(location)

        #one search from each start place.
        self.graph = graph
        self.distances = {}
        for place in start_places:
            self.distances[place] = self.travel_times_from(graph, place)

        #look up each units time to each incident.
        #none means the incident has no site, or no open road reaches it.
        self.travel = {}
        for unit_id, (unit_type, location) in self.fleet.items():
            times_from_here = self.distances[location]
            self.travel[unit_id] = {}
            for case in self.incidents:
                self.travel[unit_id][case["id"]] = times_from_here.get(case["site"])

        return self.travel

    def need_of(self, case):
        """
        the help an incident needs, using the default when the report didn't say.
        """
        return case["need"] or self.DEFAULT_NEED

    def priority(self, case, minute):
        """
        how urgent an incident is at a given minute.
        a missing severity counts as serious, and every AGEING_MINUTES of waiting
        moves the incident up one level, up to critical. Time O(1).
        """
        severity = case["severity"] or self.DEFAULT_SEVERITY
        weight = self.SEVERITY_WEIGHT[severity]

        waited = minute - case["arrival"]
        weight = weight + waited // self.AGEING_MINUTES
        weight = min(weight, max(self.SEVERITY_WEIGHT.values()))

        for level, level_weight in self.SEVERITY_WEIGHT.items():
            if level_weight == weight:
                return level

    def can_be_reached(self, case):
        """
        true if at least one unit of the right type has an open road to the incident. Time O(U).
        """
        for unit_id, (unit_type, location) in self.fleet.items():
            right_type = self.SERVES[unit_type] == self.need_of(case)
            has_road = self.travel[unit_id][case["id"]] is not None
            if right_type and has_road:
                return True
        return False

    def build_queue(self, minute, first_come=False):
        """
        put the waiting incidents in a priority queue (a heap), most urgent on top.
        incidents with no location are held, and incidents no matching unit can reach are
        put under review. Building the heap is O(I); each pop is O(log I).
        first_come=True ignores severity and serves incidents in the order they were reported,
        the first-come, first-served rule we compare against in 2.7.
        """
        if self.travel is None:
            raise ValueError("build the travel table before the queue")

        self.queue_minute = minute
        self.queue = []
        self.held = []          #no location given, so nobody can be sent yet
        self.under_review = []  #no unit of the right type can reach it

        for case in self.incidents:
            if case["arrival"] > minute:
                continue  #not reported yet
            if case["site"] is None:
                self.held.append(case)
            elif not self.can_be_reached(case):
                self.under_review.append(case)
            else:
                #the heap gives the smallest entry first, so the weight is made negative
                #to put the most urgent incident on top. Ties go to the earlier report, then the lower ID.
                weight = 0 if first_come else self.SEVERITY_WEIGHT[self.priority(case, minute)]
                self.queue.append((-weight, case["arrival"], case["id"]))

        heapify(self.queue)
        return self.queue

    def queue_order(self):
        """
        the queued incidents in the order they will be served, with the priority used
        and a short note on any rule applied. The queue itself is left untouched.
        Taking every incident off a copy of the heap is O(I log I).
        """
        heap = list(self.queue)
        order = []
        while heap:
            neg_weight, arrival, case_id = heappop(heap)
            case = self.by_id[case_id]
            level = self.priority(case, self.queue_minute)

            notes = []
            if case["severity"] is None:
                notes.append(f"no severity given, treated as {self.DEFAULT_SEVERITY}")
            if case["need"] is None:
                notes.append(f"no need given, treated as {self.DEFAULT_NEED}")
            if level != (case["severity"] or self.DEFAULT_SEVERITY):
                notes.append("moved up after waiting")
            #a tie: the next incident has the same priority and was reported in the same minute.
            if heap and heap[0][0] == neg_weight and heap[0][1] == arrival:
                notes.append(f"same priority and minute as {heap[0][2]}, lower ID goes first")

            order.append((case, level, "; ".join(notes)))
        return order

    def times_from(self, place):
        """
        minutes from a place to everywhere, reusing a search if it was already done.
        Time O((V + E) log V) the first time, O(1) after that.
        """
        if place not in self.distances:
            self.distances[place] = self.travel_times_from(self.graph, place)
        return self.distances[place]

    def nearest_hospital(self, site):
        """
        the closest hospital that can be reached from a site, and how many minutes away.
        roads are two-way, so the time from the hospital is the same as the time to it.
        Time O(H) once the hospital searches are done.
        """
        best_hospital = None
        best_minutes = None
        for hospital in self.hospitals:
            minutes = self.times_from(hospital).get(site)
            if minutes is not None and (best_minutes is None or minutes < best_minutes):
                best_hospital = hospital
                best_minutes = minutes
        return best_hospital, best_minutes

    def jobs(self):
        """
        one job for each unit an incident needs, in queue order. I03 needs two rescue teams,
        so it becomes two jobs.
        """
        jobs = []
        for case, level, note in self.queue_order():
            for _ in range(case["units_needed"]):
                jobs.append((case, level))
        return jobs

    def start_state(self):
        """
        every unit starts free at its base when dispatch begins.
        """
        state = {}
        for unit_id, (unit_type, location) in self.fleet.items():
            state[unit_id] = (self.queue_minute, location)
        return state

    def options(self, case, state, plan):
        """
        every unit that could take a job for this incident, soonest first.
        each option is (arrives, unit, free again at, free again where).
        ambulances drop the patient at the nearest hospital before they are free again.
        Time O(J + H + U log U): the plan so far, the hospitals, then sorting the units.
        """
        already_sent = []
        for row in plan:
            if row["case"] is case:
                already_sent.append(row["unit"])

        #the same for every ambulance, so it is worked out once.
        hospital, to_hospital = self.nearest_hospital(case["site"])

        options = []
        for unit_id, (unit_type, base) in self.fleet.items():
            if self.SERVES[unit_type] != self.need_of(case) or unit_id in already_sent:
                continue
            free_at, location = state[unit_id]
            drive = self.times_from(location).get(case["site"])
            if drive is None:
                continue  #no open road from where this unit is
            arrives = free_at + drive

            if unit_type == "ambulance":
                if hospital is None:
                    continue  #the patient can't be taken anywhere
                options.append((arrives, unit_id, arrives + to_hospital, hospital))
            else:
                options.append((arrives, unit_id, arrives, case["site"]))

        options.sort()
        return options

    def soonest_reason(self, options):
        """
        why the first option is picked: it is the only one, it gets there soonest,
        or it ties on time and has the lower ID.
        """
        arrives, unit_id = options[0][0], options[0][1]
        if len(options) == 1:
            return f"{unit_id} is the only matching unit that can go"
        next_arrives, next_unit = options[1][0], options[1][1]
        if next_arrives == arrives:
            #a tie: both get there at the same minute, so the lower ID is sent.
            return f"{unit_id} and {next_unit} both get there at minute {arrives}, {unit_id} has the lower ID"
        return f"{unit_id} gets there soonest (next best {next_unit} at minute {next_arrives})"

    def greedy_plan(self):
        """
        go down the queue and give each job to the matching unit that can get there
        soonest. One options() call per job, so time O(J × (J + H + U log U)) and at
        least Ω(J × U), because every unit is looked at for every job. Space O(J + U).
        """
        state = self.start_state()
        plan = []
        for case, level in self.jobs():
            options = self.options(case, state, plan)
            if not options:
                plan.append({"case": case, "level": level, "unit": None, "arrives": None,
                             "reason": "no free unit of the right type can reach it"})
                continue

            arrives, unit_id, free_at, location = options[0]
            leaves = state[unit_id][0]
            state[unit_id] = (free_at, location)
            plan.append({"case": case, "level": level, "unit": unit_id, "arrives": arrives,
                         "leaves": leaves, "free_at": free_at, "free_where": location,
                         "reason": self.soonest_reason(options)})
        return plan

    def earliest_possible_arrival(self, case):
        """
        a lower bound for branch-and-bound: no unit can arrive sooner than dispatch time
        plus the shortest drive from any place a unit could be starting from.
        Time O(I + U + H), plus one search from the incident's site the first time.
        """
        starts = set(self.hospitals)
        for unit_type, base in self.fleet.values():
            starts.add(base)
        for other in self.incidents:
            if other["id"] != case["id"] and other["site"] is not None:
                starts.add(other["site"])

        from_site = self.times_from(case["site"])
        drives = [from_site[place] for place in starts if place in from_site]
        return self.queue_minute + min(drives, default=0)

    def best_plan(self, fixed=None, explain=True):
        """
        branch-and-bound: try every way of giving the jobs (in queue order) to matching
        units and keep the plan with the lowest total of severity weight × response time.
        a branch is dropped as soon as its cost so far, plus the least the remaining incidents
        could still cost, is no better than the best plan already found.
        Recurrence T(j) = U × T(j - 1) + c, with c = O(J + H + U log U) per node,
        so the worst case is O(U^J × c) when nothing is cut. Best case Ω(J × U), when the
        first plan tried is the best and every other branch is cut straight away.
        Space O(J × U): one branch at a time, each level keeping its list of options.

        each choice gets a reason. when the plan doesn't send the soonest unit, the search is
        run again with the soonest unit fixed for that job, to show how much worse that would be.
        fixed maps a job number to the unit that must take it.
        explain=False skips the reasons, e.g. when timing the search.
        """
        fixed = fixed or {}
        jobs = self.jobs()

        #the least each remaining incident could still add, counted at its first job only.
        bound_from = [0] * (len(jobs) + 1)
        seen = set()
        first_job = []
        for case, level in jobs:
            first_job.append(case["id"] not in seen)
            seen.add(case["id"])
        for index in range(len(jobs) - 1, -1, -1):
            case, level = jobs[index]
            least = 0
            if first_job[index]:
                weight = self.SEVERITY_WEIGHT[level]
                least = weight * (self.earliest_possible_arrival(case) - case["arrival"])
            bound_from[index] = bound_from[index + 1] + least

        state = self.start_state()
        response = {}  #incident ID: minute its last unit arrives so far
        plan = []
        best = {"cost": float("inf"), "plan": None}
        self.nodes_explored = 0

        def search(index, cost):
            self.nodes_explored += 1
            if cost + bound_from[index] >= best["cost"]:
                return  #this branch can't beat the best plan found so far
            if index == len(jobs):
                best["cost"] = cost
                best["plan"] = [dict(row) for row in plan]
                return

            case, level = jobs[index]
            weight = self.SEVERITY_WEIGHT[level]
            options = self.options(case, state, plan)
            if not options:
                plan.append({"case": case, "level": level, "unit": None, "arrives": None,
                             "reason": "no free unit of the right type can reach it"})
                search(index + 1, cost)
                plan.pop()
                return

            for arrives, unit_id, free_at, location in options:
                if index in fixed and unit_id != fixed[index]:
                    continue  #another unit has been fixed for this job
                old_state = state[unit_id]
                old_response = response.get(case["id"], case["arrival"])
                new_response = max(old_response, arrives)

                state[unit_id] = (free_at, location)
                response[case["id"]] = new_response
                if unit_id == options[0][1]:
                    reason = self.soonest_reason(options)
                else:
                    reason = None  #filled in below, once the best plan is known
                plan.append({"case": case, "level": level, "unit": unit_id, "arrives": arrives,
                             "leaves": old_state[0], "free_at": free_at, "free_where": location,
                             "soonest": options[0][:2], "reason": reason})

                search(index + 1, cost + weight * (new_response - old_response))

                plan.pop()
                state[unit_id] = old_state
                if old_response == case["arrival"]:
                    del response[case["id"]]
                else:
                    response[case["id"]] = old_response

        search(0, 0)
        if fixed or not explain or best["plan"] is None:
            return best["plan"]

        #explain each choice that wasn't the soonest unit: what would sending the soonest cost?
        nodes = self.nodes_explored
        total = self.plan_summary(best["plan"])["total"]
        for index, row in enumerate(best["plan"]):
            if row["unit"] is not None and row["reason"] is None:
                soonest_arrives, soonest_unit = row["soonest"]
                other = self.best_plan(fixed={index: soonest_unit})
                extra = self.plan_summary(other)["total"] - total
                row["reason"] = (f"{soonest_unit} would get there sooner (minute {soonest_arrives}), "
                                 f"but sending {row['unit']} cuts the weighted wait by {extra}")
        self.nodes_explored = nodes  #count only the main search
        return best["plan"]

    def double_assignments(self, plan):
        """
        mistakes in a plan: a unit sent off before it is free from its last job, or sent to
        the same incident twice. an empty list means every unit does one job at a time. Time O(J).
        """
        problems = []
        busy_until = {}  #unit: minute it is free again after its last job so far
        sent = set()     #(unit, incident) pairs already in the plan
        for row in plan:
            unit_id, case_id = row["unit"], row["case"]["id"]
            if unit_id is None:
                continue
            if (unit_id, case_id) in sent:
                problems.append(f"{unit_id} is sent to {case_id} twice")
            if unit_id in busy_until and row["leaves"] < busy_until[unit_id]:
                problems.append(f"{unit_id} sets off for {case_id} at minute {row['leaves']}, "
                                f"but is busy until minute {busy_until[unit_id]}")
            sent.add((unit_id, case_id))
            busy_until[unit_id] = row["free_at"]
        return problems

    def waits(self, plan):
        """
        minutes each served incident waits, from its report to its last unit arriving. Time O(J).
        """
        reached = {}  #incident ID: minute its last unit arrives
        for row in plan:
            if row["unit"] is not None:
                case_id = row["case"]["id"]
                reached[case_id] = max(reached.get(case_id, 0), row["arrives"])

        waits = {}
        for case_id, minute in reached.items():
            waits[case_id] = minute - self.by_id[case_id]["arrival"]
        return waits

    def plan_summary(self, plan):
        """
        how good a plan is: the total severity-weighted response time, critical incidents
        reached within the target, and the longest any incident waits. Time O(J).
        """
        unserved = set()
        for row in plan:
            if row["unit"] is None:
                unserved.add(row["case"]["id"])

        total = 0
        longest = 0
        critical = 0
        critical_on_time = 0
        for case_id, wait in self.waits(plan).items():
            level = self.priority(self.by_id[case_id], self.queue_minute)
            total += self.SEVERITY_WEIGHT[level] * wait
            longest = max(longest, wait)
            if level == "critical":
                critical += 1
                if wait <= self.TARGET_CRITICAL_MINUTES:
                    critical_on_time += 1

        return {"total": total, "critical on time": f"{critical_on_time} of {critical}",
                "longest wait": longest, "not served": len(unserved)}
