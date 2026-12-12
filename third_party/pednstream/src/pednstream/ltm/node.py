import numpy as np
from collections import defaultdict
from scipy.optimize import linprog
from .link import BaseLink, Separator  # Hackstage change P8: Separator


class Node:
    def __init__(self, node_id):
        self.node_id = node_id
        self.incoming_links = []
        self.outgoing_links = []
        self.turning_fractions = None  # 1D array, the length is the number of edges
        self.mask = None
        self.q = None
        self.w = 1e-2  # penalty term for turning fractions
        self.source_num = None
        self.dest_num = None
        self.edge_num = None
        self.A_ub = None
        self.A_eq = None
        self.virtual_incoming_link = None
        self.virtual_outgoing_link = None
        self.M = 1e6  # for destination node, large constant for receiving flow
        self.demand = None  # for origin node
        # Hackstage change P1 (opt-in, set by Network): an origin's queue of people who
        # could not enter yet; backlog_series holds it after every step
        self.origin_queue = False
        self.backlog = 0.0
        self.backlog_series = None
        # Hackstage change P2 (opt-in, set by Network): a destination that takes in at most
        # this many people a step (None: no limit, as upstream); unused capacity carries over,
        # at most one person's worth
        self.sink_per_step = None
        self._sink_credit = 0.0
        self._sink_room = 0.0
        # Hackstage change P7 (opt-in, set by Network): a junction also sends the people that
        # rounding each turn down would hold back (RegularNode, classic node model)
        self.release_turn_remainders = False
        # Hackstage change P8 (opt-in, set by Network): the two directions of a walkway share its
        # end here in proportion to demand; _walkway_ends: {outgoing index: incoming index}
        self.share_walkway_ends = False
        self._walkway_ends = None
        self.mask = None  # for regular node, classic update method
        self.ods_in_turns = {}  # for recording the turns in which od pairs

        # Path finder attributes — pre-initialized to avoid hasattr checks in hot path
        self.node_turn_probs = {}  # {(o,d): {(up_node, down_node): prob}}
        self.turns_distances = {}  # {(o,d): {up_node: {down_node: distance}}}
        self.up_od_probs = defaultdict(lambda: defaultdict(int))  # {up_node: {od_pair: prob}}
        self.current_turn_probs_step = {}  # {od_pair: last_computed_timestep}

    def _create_virtual_link(self, node_id, direction, is_incoming, params: dict):
        """Helper method to create virtual links for origin and destination nodes"""
        link = BaseLink(
            link_id=f"virtual_{direction}_{node_id}",
            start_node=self if not is_incoming else None,
            end_node=self if is_incoming else None,
            simulation_steps=params["simulation_steps"],
        )
        if is_incoming:
            self.incoming_links.append(link)
            self.virtual_incoming_link = link
        else:
            self.outgoing_links.append(link)
            self.virtual_outgoing_link = link
        return link

    def init_node(self):
        """Initializes node-specific attributes based on the type."""
        # source number is the number of incoming links
        self.source_num = len(self.incoming_links)
        self.dest_num = len(self.outgoing_links)
        self.edge_num = self.dest_num * self.source_num - self.source_num
        self.mask = np.ones([self.source_num, self.source_num], dtype=bool)
        np.fill_diagonal(self.mask, False)

    def get_matrix_A(self):
        """
        Get the matrix A_ub for the linear programming problem
        """
        row_num = self.source_num + self.dest_num
        # - source_num for the link from the same source-destination pair, now it is included in the source_num
        self.A_ub = np.zeros(
            (row_num, self.edge_num + self.source_num + 2 * self.edge_num)
        )  # 2 * edge_num for the penalty term

        # set the constraints for the source node
        for i in range(self.source_num):  # S[i]
            e = np.ones(self.dest_num)
            e[i] = 0
            self.A_ub[i, i * (self.dest_num) : (i + 1) * (self.dest_num)] = e

        # set the constraints for the destination node
        for j in range(self.dest_num):  # R[j]
            for k in range(self.source_num):
                if k != j:
                    self.A_ub[self.source_num + j, j + k * (self.dest_num)] = (
                        1  # consider the flow on
                    )
                else:
                    self.A_ub[self.source_num + j, j + k * self.dest_num] = 0

        # remove the columns for the flow from the same source-destination pair
        start_idx = [i * self.dest_num + i for i in range(self.source_num)]
        self.A_ub = np.delete(self.A_ub, start_idx, axis=1)

    def update_matrix_A_eq(self, turning_fractions: np.array):
        """
        Update the turning fractions matrix A_eq more efficiently

        Args:
            turning_fractions: Array of turning fraction values
        """
        self.turning_fractions = turning_fractions
        assert len(turning_fractions) == self.edge_num

        # Initialize A_eq matrix with zeros
        self.A_eq = np.zeros((self.edge_num, self.edge_num + 2 * self.edge_num))

        for i in range(self.edge_num):
            source_idx = i // (self.dest_num - 1)
            start_ind = source_idx * (self.dest_num - 1)

            # Set turning fractions for all destinations from this source
            self.A_eq[i, start_ind : start_ind + self.dest_num - 1] = turning_fractions[
                i
            ]
            # the penalty term for the edge from the same source-destination pair should be 0
            self.A_eq[i, i] = turning_fractions[i] - 1  # the lth column is phi - 1
            self.A_eq[i, self.edge_num + i * 2 : self.edge_num + (i + 1) * 2] = (
                np.array([1, -1])
            )  # the penalty term

    def update_links(self, time_step):
        """Update the upstream link's downstream cumulative outflow
        q -->> [S1, S2, R1, R2, R3], already sum up the flows from/to the same link
        """
        assert self.q is not None
        # whether length of q is number of edges
        assert len(self.q) == self.source_num + self.dest_num

        for l, link in enumerate(self.incoming_links):
            inflow = self.q[
                l
            ]  # here inflow is from the perspective of the node, which is the outflow of the link
            link.update_cum_outflow(inflow, time_step)

        for m, link in enumerate(self.outgoing_links):
            outflow = self.q[self.source_num + m]
            link.update_cum_inflow(outflow, time_step)

    def assign_flows(self, time_step: int, type="classic"):
        """
        Get the sending and receiving flows constraints. time_step starts from 1.
        """
        s = np.zeros(self.source_num)
        r = np.zeros(self.dest_num)

        # Calculate sending flows
        for i, l in enumerate(self.incoming_links):
            if (
                hasattr(self, "virtual_incoming_link")
                and l == self.virtual_incoming_link
            ):
                s[i] = self.demand[time_step - 1]
                if self.origin_queue:  # Hackstage change P1: plus everyone still waiting
                    s[i] += self.backlog
            else:
                s[i] = l.cal_sending_flow(time_step - 1)

        # Calculate receiving flows
        ends = self._shared_ends() if self.share_walkway_ends else {}  # Hackstage change P8
        for j, l in enumerate(self.outgoing_links):
            if (
                hasattr(self, "virtual_outgoing_link")
                and l == self.virtual_outgoing_link
            ):
                # Hackstage change P2: a service capacity, if set, instead of no limit
                r[j] = self.M if self.sink_per_step is None else self._open_sink()
            elif j in ends:  # Hackstage change P8: the room alone; the end is shared below
                r[j] = l.cal_receiving_flow(time_step - 1)
            else:
                reverse_sending_flow = l.reverse_link.sending_flow[time_step - 1].copy()
                # raise Warning if reverse_sending_flow is negative
                if reverse_sending_flow < 0:
                    print(reverse_sending_flow)
                    raise Warning(
                        f"Negative reverse sending flow detected at time step {time_step}: {reverse_sending_flow}"
                    )

                r[j] = l.cal_receiving_flow_with_reverse(
                    time_step - 1, reverse_sending_flow
                )
                l.receiving_flow[time_step - 1] = r[j]
        if ends:  # Hackstage change P8
            self._share_walkway_ends(s, r, ends, time_step)

        # raise Warining if s and r has negative values
        if np.any(s < 0) or np.any(r < 0):
            raise Warning(
                f"Negative flows detected at time step {time_step}: s={s}, r={r}"
            )
        self.solve(s, r, type=type)
        if self.origin_queue:  # Hackstage change P1
            self._update_backlog(s, time_step)
        if self.sink_per_step is not None:  # Hackstage change P2
            self._update_sink_credit()
        self.update_links(time_step)

    def _update_backlog(self, s, time_step: int):
        """Hackstage change P1: whoever the origin could not send this step waits for the next.
        q[i] is what left incoming link i, here the virtual link people enter by."""
        i = next(k for k, l in enumerate(self.incoming_links) if l is self.virtual_incoming_link)
        self.backlog = max(float(s[i] - self.q[i]), 0.0)
        self.backlog_series[time_step] = self.backlog

    def _open_sink(self) -> float:
        """Hackstage change P2: whole people the destination can take in this step."""
        self._sink_room = self._sink_credit + self.sink_per_step if self.sink_per_step > 0 else 0.0
        return float(np.floor(self._sink_room))

    def _update_sink_credit(self):
        """Hackstage change P2: carry unused capacity over, at most one person's worth, so an
        idle bar can't save up a burst. q[source_num + j] is what entered outgoing link j."""
        j = next(k for k, l in enumerate(self.outgoing_links) if l is self.virtual_outgoing_link)
        served = self.q[self.source_num + j]
        self._sink_credit = min(max(self._sink_room - served, 0.0), 1.0)

    def _shared_ends(self) -> dict:
        """Hackstage change P8: {outgoing index j: incoming index k} of the walkways that end here,
        where incoming link k is outgoing link j's other direction (a separator's two directions
        have lanes of their own and keep upstream's rule). Turn i runs from incoming link
        _turn_from[i] to outgoing link _turn_to[i] (edge layout as in RegularNode._set_edge_flows)."""
        if self._walkway_ends is None:
            self._walkway_ends = {
                j: next(k for k, l in enumerate(self.incoming_links) if l is way_in.reverse_link)
                for j, way_in in enumerate(self.outgoing_links)
                if way_in is not self.virtual_outgoing_link and not isinstance(way_in, Separator)
            }
            k, j = np.divmod(np.arange(self.edge_num), self.dest_num - 1)
            self._turn_from, self._turn_to = k, j + (j >= k)
        return self._walkway_ends

    def _share_walkway_ends(self, s, r, ends: dict, time_step: int):
        """Hackstage change P8. Upstream, the way into a walkway gets its room minus everyone who
        wants to come out of the walkway at this end (the other direction's sending flow), and the
        smoothing of the receiving flow keeps the result: a crowd at jam sends about 0.85 of the
        width's capacity, so where two crowds meet head-on both ways in can stay at 0 for good.
        Instead, when the people who want out (x) and the people who want in (e: turning fractions
        x sending flows, at most the room) need more than the end carries (c: the wider of its two
        gate openings x k_critical x free-flow speed x step), each direction gets c in proportion
        to its demand, rounded down to whole people and at least 1; otherwise both pass in full.
        The room on the walkway still counts both directions, as upstream."""
        want = np.bincount(self._turn_to, weights=self.turning_fractions * s[self._turn_from],
                           minlength=self.dest_num)
        exits = []
        for j, k in ends.items():
            way_in, way_out = self.outgoing_links[j], self.incoming_links[k]
            x, e = s[k], min(want[j], r[j])
            c = (max(way_in.back_gate_width, way_out.front_gate_width)
                 * way_in.k_critical * way_in.free_flow_speed * way_in.unit_time)
            if x > 0 and e > 0 and x + e > c:
                r[j] = min(r[j], max(np.floor(c * e / (x + e)), 1.0))
                exits.append((k, max(np.floor(c * x / (x + e)), 1.0)))
            way_in.receiving_flow[time_step - 1] = r[j]
        for k, cap in exits:
            s[k] = min(s[k], cap)

    def solve(self, s, r, type="classic"):
        return


class OneToOneNode(Node):
    def __init__(self, node_id):
        super().__init__(node_id)

    def solve(self, s, r, type="classic"):
        """
        q = [S0, S1, R0, R1], S1 and R1 are virtual links
        """
        # Ensure non-negative flows by using maximum of 0 and the minimum flow
        self.q = np.array(
            [
                np.min([s[0], r[1]]),
                np.min([s[1], r[0]]),
                np.min([s[1], r[0]]),
                np.min([s[0], r[1]]),
            ]
        )
        if np.any(self.q < 0):
            raise Warning(f"Negative flows detected: {self.q}")
        return


class RegularNode(Node):
    def __init__(self, node_id):
        super().__init__(node_id)
        self.edge_flows = None  # [(incoming idx, outgoing idx, flow)], used by ODTracker

    def _set_edge_flows(self, edge_q):
        """Keep the flow of every turn (edge i: incoming i // (dest_num-1) to the
        (i % (dest_num-1))-th outgoing link, skipping the U-turn)."""
        n = self.dest_num - 1
        edges = []
        for i, g in enumerate(edge_q):
            k, j = divmod(i, n)
            if j >= k:
                j += 1
            edges.append((k, j, float(g)))
        self.edge_flows = edges

    def solve(self, s, r, type="classic"):
        if type == "optimal":
            self.update_matrix_A_eq(
                self.turning_fractions
            )  # update the matrix A_eq for the turning fractions
            # solve the linear programming problem
            w = self.w * np.ones(2 * self.edge_num)  # variables for the penalty term
            c = -1 * np.ones(self.edge_num)  # variables for the flow
            c = np.concatenate((c, w))
            assert self.edge_num > 0
            b_ub = np.concatenate((s, r))

            if self.A_eq is not None:
                res = linprog(
                    c,
                    A_ub=self.A_ub,
                    A_eq=self.A_eq,
                    b_ub=b_ub,
                    b_eq=np.zeros(self.edge_num),
                )
            else:
                res = linprog(c, A_ub=self.A_ub, b_ub=b_ub)
            if res.success:
                self._set_edge_flows(np.floor(res.x[: self.edge_num]))
                flows = self.A_ub @ np.floor(res.x)
                # Ensure non-negative flows and round down to nearest integer
                self.q = np.maximum(0, flows)
            return
        if type == "classic":
            # use the update method originally from LTM paper
            s_tiled = np.tile(s, (self.source_num, 1))
            p = self.turning_fractions.reshape(self.dest_num, self.source_num - 1)
            # Add zero diagonal elements to make it a square matrix (m x m)
            p_square = np.zeros((self.dest_num, self.source_num))
            # Fill non-diagonal elements with the reshaped turning fractions
            p_square[self.mask] = p.flatten()
            p = p_square

            weighted_s_frac = p * s_tiled.T  # 2
            row_sums = np.sum(weighted_s_frac, axis=0, keepdims=True)  # 2
            weighted_s = weighted_s_frac / np.where(row_sums != 0, row_sums, 1e-5)  # 2
            weighted_sr = r * weighted_s  # 2

            flows_list = []
            for i in range(self.edge_num):
                source_idx = i // (self.dest_num - 1)
                destination_idx = i % (self.dest_num - 1)
                g_ij = min(
                    self.turning_fractions[i] * s[source_idx],
                    weighted_sr[source_idx][self.mask[source_idx, :]][destination_idx],
                )  # do not use min # 2
                flows_list.append(g_ij)
            edge_q = np.floor(np.array(flows_list))
            if self.release_turn_remainders:  # Hackstage change P7
                edge_q = self._release_remainders(np.array(flows_list), edge_q, r)
            self._set_edge_flows(edge_q)
            flows = self.A_ub[:, : self.edge_num] @ edge_q
            self.q = np.maximum(0, flows)
            return
        else:
            raise ValueError(f"Invalid type: {type}")

    def _release_remainders(self, g, edge_q, r):
        """Hackstage change P7. Rounding each turn's flow g down holds back up to one person per
        turn, so the last people of a flow never left (1 person split 0.5/0.3/0.2 sends 0/0/0).
        Instead, each incoming walkway sends floor(sum of its turns) people, never more than it
        holds (its sending flow): the extra people
        go to turns drawn in proportion to their remainders (systematic sampling, so the count
        is exact and each turn's expected flow follows its remainder), while the outgoing
        walkway has room."""
        n = self.dest_num - 1
        room = np.floor(r + 1e-9) - self.A_ub[self.source_num:, : self.edge_num] @ edge_q
        for k in range(self.source_num):
            turns = slice(k * n, (k + 1) * n)
            frac = g[turns] - edge_q[turns]
            extra = int(np.floor(g[turns].sum() + 1e-9) - edge_q[turns].sum())
            if extra <= 0:
                continue
            cum = np.cumsum(frac * extra / frac.sum())
            picks = np.searchsorted(cum, np.random.random() + np.arange(extra), side="right")
            for i in np.minimum(picks, np.flatnonzero(frac > 0)[-1]):
                j = i if i < k else i + 1  # turn i of walkway k leads to outgoing walkway j
                if room[j] >= 1:
                    edge_q[k * n + i] += 1
                    room[j] -= 1
        return edge_q
