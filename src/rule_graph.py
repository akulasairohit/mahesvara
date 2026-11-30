"""
Typed Directed Rule Graph & Hardware Compiler for Panini's Ashtadhyayi.

Loads ALL ~3,983 sutras from `ashtadhyayi/1.1.txt` - `8.4.txt` into a typed
directed graph with:
  - 13-bit hardware Sutra addresses: [3b adhyaya (0..7) | 2b pada (0..3) | 8b sutra (1..223)]
  - 5 explicit edge types: ANUVRITTI, ADHIKARA, SAMJNA, APAVADA, TRIPADI_SEQ
  - Automatic compilation of APAVADA edges -> Boolean inhibitory gates & Verilog wires
  - Topological DAG verification & 8.2.1 Tripadi isolation check
"""

from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, List, Set, Tuple


class EdgeType(str, Enum):
    ANUVRITTI = "ANUVRITTI"      # Forward contextual inheritance (DAG)
    ADHIKARA = "ADHIKARA"        # Section header scope (DAG)
    SAMJNA = "SAMJNA"            # Reference to Adhyaya 1 technical definition
    APAVADA = "APAVADA"          # Inhibitory blocking: src (exception) blocks dst (general)
    TRIPADI_SEQ = "TRIPADI_SEQ"  # Strictly ordered 1-way pipeline edge (8.2-8.4)


@dataclass(frozen=True)
class SutraNode:
    sutra_id: str      # e.g. "6.1.77"
    adhyaya: int       # 1..8
    pada: int          # 1..4
    sutra_num: int     # 1..223
    addr_13b: int      # [3b adhyaya-1 | 2b pada-1 | 8b sutra_num]
    is_tripadi: bool   # True iff adhyaya == 8 and pada >= 2 (8.2.1)
    text: str


@dataclass(frozen=True)
class RuleEdge:
    src: str
    dst: str
    kind: EdgeType
    note: str = ""


class AshtadhyayiRuleGraph:
    """Full 3,983-node Ashtadhyayi Typed Directed Rule Graph & Hardware Compiler."""

    def __init__(self, ashta_dir: Path | None = None):
        if ashta_dir is None:
            ashta_dir = Path(__file__).resolve().parent.parent / "ashtadhyayi"
        self.ashta_dir = Path(ashta_dir)
        self.nodes: Dict[str, SutraNode] = {}
        self.by_addr: Dict[int, SutraNode] = {}
        self.edges: List[RuleEdge] = []
        self._load_all_sutras()
        self._add_verified_core_edges()

    @staticmethod
    def pack_addr_13b(adhyaya: int, pada: int, sutra_num: int) -> int:
        assert 1 <= adhyaya <= 8
        assert 1 <= pada <= 4
        assert 1 <= sutra_num <= 255
        return (((adhyaya - 1) & 0x7) << 10) | (((pada - 1) & 0x3) << 8) | (sutra_num & 0xFF)

    @staticmethod
    def unpack_addr_13b(addr: int) -> Tuple[int, int, int]:
        adhyaya = ((addr >> 10) & 0x7) + 1
        pada = ((addr >> 8) & 0x3) + 1
        sutra_num = addr & 0xFF
        return adhyaya, pada, sutra_num

    def _load_all_sutras(self) -> None:
        for adh in range(1, 9):
            for pad in range(1, 5):
                fpath = self.ashta_dir / f"{adh}.{pad}.txt"
                lines = [ln.strip() for ln in fpath.read_text(encoding="utf-8").splitlines() if ln.strip()]
                for idx, txt in enumerate(lines, start=1):
                    sid = f"{adh}.{pad}.{idx}"
                    addr = self.pack_addr_13b(adh, pad, idx)
                    assert addr not in self.by_addr, f"13-bit address collision at {sid}"
                    node = SutraNode(
                        sutra_id=sid,
                        adhyaya=adh,
                        pada=pad,
                        sutra_num=idx,
                        addr_13b=addr,
                        is_tripadi=(adh == 8 and pad >= 2),
                        text=txt,
                    )
                    self.nodes[sid] = node
                    self.by_addr[addr] = node

    def add_edge(self, src: str, dst: str, kind: EdgeType, note: str = "") -> None:
        assert src in self.nodes, f"Unknown src sutra: {src}"
        assert dst in self.nodes, f"Unknown dst sutra: {dst}"
        self.edges.append(RuleEdge(src=src, dst=dst, kind=kind, note=note))

    def _add_verified_core_edges(self) -> None:
        """Wire verified structural edges for our 3-stage pipeline (Svara, Tripadi, It-Lopa, Tinanta)."""
        # Adhikara (section headers)
        for dst in ("6.1.77", "6.1.78", "6.1.87", "6.1.88", "6.1.97", "6.1.101", "6.1.109"):
            self.add_edge("6.1.72", dst, EdgeType.ADHIKARA, "samhitayam")
        for dst in ("6.1.87", "6.1.88", "6.1.97", "6.1.101", "6.1.109"):
            self.add_edge("6.1.84", dst, EdgeType.ADHIKARA, "ekah purvaparayoh")
        for dst in ("8.2.39", "8.4.40", "8.4.41", "8.4.55"):
            self.add_edge("8.2.1", dst, EdgeType.ADHIKARA, "purvatrasiddham")

        # Samjna (Adhyaya 1 definitions referenced by operational rules)
        self.add_edge("1.1.1", "6.1.88", EdgeType.SAMJNA, "vrddhir adaic")
        self.add_edge("1.1.2", "6.1.87", EdgeType.SAMJNA, "adeng gunah")
        self.add_edge("1.1.2", "7.3.84", EdgeType.SAMJNA, "adeng gunah")
        self.add_edge("1.1.51", "6.1.87", EdgeType.SAMJNA, "ur an raparah")
        self.add_edge("1.1.51", "7.3.84", EdgeType.SAMJNA, "ur an raparah")
        self.add_edge("1.1.69", "6.1.101", EdgeType.SAMJNA, "anudit savarnasya")
        self.add_edge("1.1.71", "6.1.77", EdgeType.SAMJNA, "adirantyena saheta")

        # Anuvritti (contextual carryover)
        self.add_edge("6.1.77", "6.1.78", EdgeType.ANUVRITTI, "aci")
        self.add_edge("6.1.77", "6.1.87", EdgeType.ANUVRITTI, "aci")
        self.add_edge("6.1.87", "6.1.88", EdgeType.ANUVRITTI, "at")
        self.add_edge("1.3.2", "1.3.9", EdgeType.ANUVRITTI, "it -> tasya lopah")
        self.add_edge("1.3.3", "1.3.9", EdgeType.ANUVRITTI, "it -> tasya lopah")

        # Apavada (inhibitory blocking: exception -> general)
        self.add_edge("6.1.101", "6.1.87", EdgeType.APAVADA, "savarna dirgha blocks guna")
        self.add_edge("6.1.101", "6.1.77", EdgeType.APAVADA, "savarna dirgha blocks yan")
        self.add_edge("6.1.88", "6.1.87", EdgeType.APAVADA, "vrddhi blocks guna")
        self.add_edge("6.1.109", "6.1.78", EdgeType.APAVADA, "purvarupa blocks ayadi")

        # Tripadi strictly ordered 1-way pipeline edges (8.2.1)
        self.add_edge("8.2.39", "8.4.40", EdgeType.TRIPADI_SEQ, "jashtva -> scutva")
        self.add_edge("8.4.40", "8.4.41", EdgeType.TRIPADI_SEQ, "scutva -> stutva")
        self.add_edge("8.4.41", "8.4.55", EdgeType.TRIPADI_SEQ, "stutva -> cartva")

        # --- Expanded Subanta (Consonant / r-stem / Pronoun) Structural Edges ---
        for dst in ("8.2.7", "8.2.30", "8.2.31", "8.2.42", "8.2.66", "8.3.15", "8.3.59", "8.4.1"):
            self.add_edge("8.2.1", dst, EdgeType.ADHIKARA, "purvatrasiddham")

        # Samjna links: Sarvanamasthana (1.1.42-43), Pada (1.4.17), Bha (1.4.18), Sarvanaman (1.1.27)
        for dst in ("6.4.8", "6.4.10", "6.4.11", "7.1.70"):
            self.add_edge("1.1.42", dst, EdgeType.SAMJNA, "sarvanamasthana strong stem")
            self.add_edge("1.1.43", dst, EdgeType.SAMJNA, "sut anapumsakasya")
        self.add_edge("1.4.17", "8.2.7",  EdgeType.SAMJNA, "pada -> nalopah pratipadikantasya")
        self.add_edge("1.4.17", "8.2.39", EdgeType.SAMJNA, "pada -> jhalam jaso 'nte")
        self.add_edge("1.4.18", "6.4.134", EdgeType.SAMJNA, "bha -> allopo 'nah")
        for dst in ("7.1.14", "7.1.15", "7.1.17", "7.1.52"):
            self.add_edge("1.1.27", dst, EdgeType.SAMJNA, "sarvadini sarvanamani")

        # Subanta & Pronoun Apavada blocking edges
        self.add_edge("7.1.14", "7.1.13", EdgeType.APAVADA, "sarvanamnah smai blocks ner yah")
        self.add_edge("7.1.15", "7.1.12", EdgeType.APAVADA, "smatsminau blocks inatsyah")
        self.add_edge("7.1.52", "7.1.54", EdgeType.APAVADA, "sarvanama sut (-sam) blocks nut (-nam)")
        self.add_edge("7.1.24", "7.1.23", EdgeType.APAVADA, "ato 'm blocks svamor napumsakat luk")
        self.add_edge("6.1.68", "4.1.2",  EdgeType.APAVADA, "aprkta su-lopa after consonant/ni/ap")

        # Expanded Tripadi 1-way sequence edges (8.2 -> 8.3 -> 8.4)
        self.add_edge("8.2.7",  "8.2.39", EdgeType.TRIPADI_SEQ, "n-lopa invisible to jashtva")
        self.add_edge("8.2.30", "8.2.39", EdgeType.TRIPADI_SEQ, "coh kuh -> jashtva")
        self.add_edge("8.2.31", "8.2.39", EdgeType.TRIPADI_SEQ, "ho dhah -> jashtva")
        self.add_edge("8.2.42", "8.4.1",  EdgeType.TRIPADI_SEQ, "nistha natva -> general natva")
        self.add_edge("8.2.66", "8.3.15", EdgeType.TRIPADI_SEQ, "sasajuso ruh -> visarjaniyah")
        self.add_edge("8.3.59", "8.4.41", EdgeType.TRIPADI_SEQ, "satva -> stutva")

        # --- Expanded Targeted Krdanta & Tinanta Edges (~28 Core Sutras) ---
        for dst in ("3.1.96", "3.1.133", "3.2.102", "3.2.124", "3.3.10", "3.4.21"):
            self.add_edge("3.1.91", dst, EdgeType.ADHIKARA, "dhatoh krt suffixes")
        self.add_edge("1.1.26", "3.2.102", EdgeType.SAMJNA, "ktaktavatu nistha")
        self.add_edge("1.1.26", "8.2.42",  EdgeType.SAMJNA, "nistha dental assimilation")
        self.add_edge("1.1.45", "6.1.15",  EdgeType.SAMJNA, "samprasarana in kiti")

        # Krdanta & Tinanta Anuvritti / Adhikara links
        self.add_edge("3.1.7",   "6.1.9",   EdgeType.ANUVRITTI, "san desiderative -> reduplication")
        self.add_edge("3.2.115", "3.4.82",  EdgeType.ANUVRITTI, "parokse lit -> nalatusus endings")
        for dst in ("7.4.59", "7.4.60", "7.4.62"):
            self.add_edge("6.1.8", dst, EdgeType.ANUVRITTI, "lit dvirvacana -> abhyasa ops")
        for dst in ("6.4.37", "6.4.42", "6.4.66", "6.4.111", "7.4.46"):
            self.add_edge("6.4.1", dst, EdgeType.ADHIKARA, "angasya root mutations")

        # Krdanta & Tinanta Apavada blocking edges
        self.add_edge("7.1.37", "3.4.21", EdgeType.APAVADA, "samase lyap blocks ktva")
        self.add_edge("7.3.77", "7.3.84", EdgeType.APAVADA, "isugamiyamam chah blocks guna")
        self.add_edge("7.3.78", "7.3.84", EdgeType.APAVADA, "piba/tistha/pasya/yaccha blocks guna")
        self.add_edge("7.4.46", "6.4.66", EdgeType.APAVADA, "do daddhoh (datta) blocks stha-it")

    def verify_dag(self, edge_types: Set[EdgeType]) -> Tuple[bool, List[str]]:
        """Kahn's topological sort verifying zero cycles on the selected edge types."""
        sub_edges = [e for e in self.edges if e.kind in edge_types]
        active_nodes: Set[str] = set()
        indeg: Dict[str, int] = {}
        adj: Dict[str, List[str]] = {}
        for e in sub_edges:
            active_nodes.add(e.src)
            active_nodes.add(e.dst)
            adj.setdefault(e.src, []).append(e.dst)
            indeg[e.dst] = indeg.get(e.dst, 0) + 1
            indeg.setdefault(e.src, 0)

        q = deque(sorted(n for n in active_nodes if indeg[n] == 0))
        order: List[str] = []
        while q:
            u = q.popleft()
            order.append(u)
            for v in adj.get(u, []):
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)
        return len(order) == len(active_nodes), order

    def verify_tripadi_isolation(self) -> bool:
        """Verify ZERO edges cross backward from Tripadi (8.2-8.4) into Sapadasaptadhyayi (1.1-8.1)."""
        for e in self.edges:
            if self.nodes[e.src].is_tripadi and not self.nodes[e.dst].is_tripadi:
                return False
        return True

    def compile_apavada_verilog(self, rule_ids: List[str]) -> str:
        """Compile APAVADA edges directly from the Rule Graph into Verilog inhibitory wires."""
        blockers: Dict[str, List[str]] = {r: [] for r in rule_ids}
        for e in self.edges:
            if e.kind == EdgeType.APAVADA and e.src in blockers and e.dst in blockers:
                blockers[e.dst].append(e.src)

        lines = ["// Auto-compiled from AshtadhyayiRuleGraph APAVADA edges:"]
        for r in rule_ids:
            tag = r.replace(".", "_")
            if not blockers[r]:
                lines.append(f"wire win_{tag} = raw_{tag};")
            else:
                terms = " && ".join(f"!win_{b.replace('.', '_')}" for b in sorted(blockers[r]))
                lines.append(f"wire win_{tag} = raw_{tag} && {terms};")
        return "\n".join(lines)


if __name__ == "__main__":
    g = AshtadhyayiRuleGraph()
    tripadi_cnt = sum(1 for n in g.nodes.values() if n.is_tripadi)
    sapada_cnt = len(g.nodes) - tripadi_cnt
    print(f"Loaded Ashtadhyayi Rule Graph: {len(g.nodes):,} nodes "
          f"(Sapadasaptadhyayi={sapada_cnt:,}, Tripadi={tripadi_cnt:,}), {len(g.edges)} typed edges")
    ok_inherit, _ = g.verify_dag({EdgeType.ANUVRITTI, EdgeType.ADHIKARA, EdgeType.SAMJNA})
    ok_apavada, _ = g.verify_dag({EdgeType.APAVADA})
    ok_tripadi, _ = g.verify_dag({EdgeType.TRIPADI_SEQ})
    ok_iso = g.verify_tripadi_isolation()
    print(f"  Compile-Time Layer DAG (ANUVRITTI/ADHIKARA/SAMJNA): {'PASS' if ok_inherit else 'FAIL'}")
    print(f"  Runtime Blocking Layer DAG (APAVADA):               {'PASS' if ok_apavada else 'FAIL'}")
    print(f"  Tripadi Pipeline Layer DAG (TRIPADI_SEQ):           {'PASS' if ok_tripadi else 'FAIL'}")
    print(f"  8.2.1 Tripadi Isolation (no backward edges):        {'PASS' if ok_iso else 'FAIL'}")
    assert ok_inherit and ok_apavada and ok_tripadi and ok_iso
    print("\n" + g.compile_apavada_verilog(["6.1.101", "6.1.88", "6.1.87", "6.1.77", "6.1.109", "6.1.78"]))
