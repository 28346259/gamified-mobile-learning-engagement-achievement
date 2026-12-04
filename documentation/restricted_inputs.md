# Restricted input contract

These files are not included in the public repository. The model script requires a linked student-level analytical table (107 rows) and a participation table (1,605 rows). Keep both outside the Git repository. They contain pseudonymous, not necessarily anonymous, individual records.

Student file fields: id, section, group, G, CAR, IAPR, participation_rate, zero_participation, achievement_pre, achievement_post, motivation_pre, motivation_post; A_legacy/A_strict/A_relaxed, M_legacy/M_strict/M_relaxed, J_legacy/J_strict/J_relaxed boolean eligibility flags; Bpre_B_PRE1–40, Bpost_B_POST1–40, Mpre_M_PRE1–29, Mpost_M_POST1–29. Achievement items 0/1; motivation items 1–5. Missing assessments remain missing. Scores 0–100 and 1–5 respectively.

Participation file: id, section, G, group, week, item, participation, item_type. 15 binary observations per student. Optional alternate file has identical schema and uses matched positive records with unlisted opportunities treated as zero. The public package does not contain this alternate input.

The script expects already-linked analytical datasets. It does not reconstruct identity linkage from raw sources.
