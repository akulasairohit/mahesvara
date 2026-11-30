import PaniniProofs.SandhiCore
import PaniniProofs.PingalaCore
import PaniniProofs.TripadiCore
import PaniniProofs.RuleGraph
import PaniniProofs.MeterClassifier
import PaniniProofs.VisargaCore
import PaniniProofs.Adhyaya1Core
import PaniniProofs.Adhyaya2Core
import PaniniProofs.Pada3_1Core
import PaniniProofs.Pada3_2Core
import PaniniProofs.Pada3_3_4Core
import PaniniProofs.Adhyaya4_5Core
import PaniniProofs.Adhyaya6_8Core
import PaniniProofs.StemBootstrap
import PaniniProofs.MahesvaraCodec

-- Axiom audit: verify ZERO `sorryAx` and ZERO custom axioms!
#print axioms Panini.SandhiCore.sandhi_mutual_exclusion
#print axioms Panini.SandhiCore.sandhi_vowel_complete
#print axioms Panini.SandhiCore.sandhi_apavada_blocks
#print axioms Panini.SandhiCore.sandhi_one_cycle_termination
#print axioms Panini.PingalaCore.uddista_nasta_inv
#print axioms Panini.PingalaCore.nasta_uddista_inv
#print axioms Panini.PingalaCore.sankhya_eq_pow2
#print axioms Panini.PingalaCore.meru_diag
#print axioms Panini.TripadiCore.stage8239_idempotent
#print axioms Panini.TripadiCore.stage8440_idempotent
#print axioms Panini.TripadiCore.stage8441_idempotent
#print axioms Panini.TripadiCore.stage8455_idempotent
#print axioms Panini.TripadiCore.scutva_stutva_disjoint
#print axioms Panini.TripadiCore.tripadi_classical_derivations
#print axioms Panini.RuleGraph.apavada_blocks_general
#print axioms Panini.RuleGraph.rule_graph_unique_winner
#print axioms Panini.RuleGraph.tripadi_addr_gate_exact
#print axioms Panini.MeterClassifier.meters_pairwise_disjoint
#print axioms Panini.MeterClassifier.indravajra_upendravajra_one_bit_diff
#print axioms Panini.VisargaCore.visarga_mutual_exclusion
#print axioms Panini.VisargaCore.visarga_classical_cases
#print axioms Panini.Adhyaya1Core.vrddhi_guna_disjoint
#print axioms Panini.Adhyaya1Core.savarna_blocks_vowel_consonant
#print axioms Panini.Adhyaya1Core.it_lopa_1_3_4_blocks_1_3_3
#print axioms Panini.Adhyaya1Core.panini_laghu_guru_partition
#print axioms Panini.Adhyaya2Core.vibhakti_in_range
#print axioms Panini.Adhyaya2Core.abhihita_always_prathama
#print axioms Panini.Adhyaya2Core.active_passive_duality
#print axioms Panini.Pada3_1Core.passive_always_yak
#print axioms Panini.Pada3_1Core.active_vikarana_bijective
#print axioms Panini.Pada3_1Core.vikarana_apavada_blocks_sap
#print axioms Panini.Pada3_2Core.pada3_2_lakara_exact_one
#print axioms Panini.Pada3_2Core.pada3_2_apavada_blocks
#print axioms Panini.Pada3_3_4Core.tin_matrix_18_bounds
#print axioms Panini.Pada3_3_4Core.tin_matrix_18_injective
#print axioms Panini.Pada3_3_4Core.sarvadhatuka_ardhadhatuka_partition
#print axioms Panini.Pada3_3_4Core.lyap_7_1_37_blocks_ktva
#print axioms Panini.Pada3_3_4Core.tuk_6_1_71_iff_short_vowel
#print axioms Panini.Pada3_3_4Core.abhyasa_idempotent
#print axioms Panini.Adhyaya4_5Core.sup_matrix_21_bounds
#print axioms Panini.Adhyaya4_5Core.sup_matrix_21_injective
#print axioms Panini.Adhyaya4_5Core.consonant_stem_grade_partition
#print axioms Panini.Adhyaya4_5Core.sarvanama_apavada_blocks_general
#print axioms Panini.Adhyaya4_5Core.allopa_6_4_137_cluster_gate
#print axioms Panini.Adhyaya6_8Core.anit_blocks_it_augment
#print axioms Panini.Adhyaya6_8Core.satva_idempotent
#print axioms Panini.Adhyaya6_8Core.satva_never_after_a
#print axioms Panini.StemBootstrap.bootstrap_monotone
#print axioms Panini.StemBootstrap.bootstrap_iter_sound
#print axioms Panini.StemBootstrap.bootstrap_fixed_point_stable

#print axioms Panini.MahesvaraCodec.mahesvara10_bounds
#print axioms Panini.MahesvaraCodec.mahesvara10_unpack_pack
#print axioms Panini.MahesvaraCodec.mahesvara10_pack_unpack
#print axioms Panini.MahesvaraCodec.mahesvara6_bytes_bounds
#print axioms Panini.MahesvaraCodec.mahesvara6_quad_roundtrip
#print axioms Panini.MahesvaraCodec.mahesvara6_bytes_bijective
#print axioms Panini.MahesvaraCodec.self_framing_tail_exact
