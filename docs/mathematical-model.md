# Mathematical model

This model defines the correspondence required by the [design requirements](design-requirements.md) and measured by the [verification requirements](verification-requirements.md). The [artifact formats](artifact-formats.md) define interchange representations.

## Objects, edges, and names

For an object format $a$, write $\operatorname{payload}(x)$ for the raw payload of object $x$, $t(x)$ for its type, and $h_a(x)$ for its identifier. In Git's initial formats, the hash input is the ASCII type, a space, the ASCII decimal payload length, a NUL byte, and the payload. The payload is the uncompressed Git object data, with embedded identifiers, headers, and signatures as stored.

Let $G_a=(V_a,E_a,s_a,t_a,\tau_a,\lambda_a)$ be a finite directed typed multigraph. Its vertices $V_a$ are the distinct scoped objects, $s_a,t_a$ give edge endpoints, $\tau_a$ assigns vertex types, and $\lambda_a$ supplies edge kinds and labels. The selected named refs and any additional approved roots generate $V_a$ by native closure. A source identifier is admitted only if it identifies one well-formed object in scope. The verifier must check identifiers against the corresponding bytes.

| Origin | Native local edges and labels |
| --- | --- |
| Blob | None |
| Tree | One edge per local entry, labeled by its byte name, mode, and ordinal. Mode constrains the target type. |
| Commit | One tree edge and one edge per parent, labeled by parent ordinal starting at zero. |
| Annotated tag | One target edge, labeled by target kind and declared target type. The immediate target can itself be a tag. |

Parallel edge occurrences are distinct even when they share endpoints. Only the general model permits Gitlinks. They are external entry occurrences with the same tree label fields and an external identifier. An explicit external correspondence is needed to compare their targets. Gitlink identifiers do not create local vertices, even when the same identifier appears in the local object database. Tree comparisons include both local and external entries in their original order.

Named refs form a separate table indexed by exact name bytes. A direct ref selects an immediate vertex. A symbolic ref selects an immediate name and resolves independently through an admitted, acyclic chain. The named-reference graph is separate from the native object graph. Selected names are closed under existing immediate symbolic targets. The only admitted unresolved endpoint is unborn HEAD pointing directly to an absent local branch. Represent that endpoint by $\bot$, outside the native vertex set. Only resolved selected refs and explicit roots generate the native scope, which may be empty in the general model or a proposal. DR-048 restricts execution. Lightweight tags are named refs in this table. Referenced annotated tags are vertices. Roots can be shared, and the object graph may contain disconnected components or histories with multiple parentless commits.

## Physical inventory and disposition

### General model

Fix the source format, a quiescent storage snapshot and qualified inspection and ordinary access profiles. The following sets refer to that **same original state**. The access profile may use a faithful isolated view. Inspection and Git access use the existing storage without repair or reconstruction of missing metadata. Reject unsupported storage before forming the decision set.

* $P$ contains distinct physical object occurrences, keyed by store, container and extent. A loose frame and two entries in different packs give three occurrences. Account separately for all containers, indexes, dependencies and metadata affecting interpretation. Let $U$ contain unidentified, incomplete or unsupported storage evidence, including unresolved ranges or dependencies. An incomplete walk or unknown boundary itself leaves an unresolved obligation in $U$. An empty list after a failed scan cannot establish $U=\varnothing$.
* Ordinary qualified physical inspection, independent of Git discovery, gives a partial map $d:P\rightharpoonup L$ to logical objects, identified by exact native frames. For admission require a complete supported storage census, $U=\varnothing$, $\operatorname{dom}d=P$ and $L=d(P)$. For any two occurrences, equality of native IDs SHALL be equivalent to byte equality of the decoded frames. Check every claimed identity too. Distinct encodings of identical frames retain all occurrences but one logical object. Reject divergent frames under one ID, mismatched claims and unresolved copies even if another copy reads correctly. These conditions concern physical identity. Transformation requires further semantic validation.
* Use $h_S$ for the native source hash on all of $L$, including objects outside the scoped graph. Identify each validated object with its unique full ID only after checking the frame invariant. Let $E$ contain independently matched objects from successful complete ordinary enumeration and $F$ those successfully retrieved by ordinary full-ID lookup over **all** $h_S(L)$. Require exact type, length, identity and payload agreement wherever returned. For an admitted baseline require $E=F=D\subseteq L$, with no unexpected results, duplicate logical rows or unresolved outcomes. Disagreement blocks admission. A failed command or omitted test does not prove absence. Let $H=L\setminus D$ be independently validated objects absent from both. Require $D\cap H=\varnothing$ and $D\cup H=L=d(P)$. Independently establish the right-hand side from every original occurrence before classifying discovery. The partition is a consistency check only. A negative Git result supplies no identity or bytes. A future separately qualified profile could admit a nonempty $H$ only where the ordinary qualified inspection and Git access contracts establish the difference and all applicable transformation obligations without recovery. Otherwise reject. A profile that guarantees Git visibility for all supported objects requires $D=L$ and $H=\varnothing$.

Use $N(R)$ for least closure of roots $R$ under all local native edges. Reject missing or invalid required targets. Let $T$ be the resolved selected tips and $B$ the separately listed ordinary additional roots, $B\subseteq D$. Compute

$$
V_0=N(T\cup B),\qquad A=H\setminus V_0,\qquad
I\mathbin{\dot\cup} X=A,\qquad V_S=N(T\cup B\cup I).
$$

For the frozen decision set $A$ require a total single-valued function $f:A\to\{\mathrm{INCLUDE},\mathrm{EXCLUDE}\}$ keyed by full native ID. Its respective inverse images are $I$ and $X$. No decision is admissible outside $A$. A requested hidden additional root outside $V_0$ enters through INCLUDE. Hidden objects already required in $V_0$ are mandatory. The final explicit root set is exactly $B\cup I$. Require $V_0\subseteq V_S\subseteq L$, $X\cap V_S=\varnothing$ and $H\setminus V_S=X$. Thus an inclusion reaching another member of $A$ requires that object's own INCLUDE even if redundant as a root. Reject any intersection with EXCLUDE. Recompute from the base after edits. Neither $D\setminus V_S$ nor a second physical copy generates an extra disposition. Empty $V_S$ requires empty $V_0$ and $I$, with every member of $H$ explicitly excluded. See DR-039–040 and AF-026–027.

### Mandatory initial-release restriction

For each source independently establish OC-021 original interpretation and OC-018 complete physical reference state before deriving selected names. Project exact loose-over-packed precedence without losing physical evidence. Apply OC-019 and OC-022–023 to the entire object store. For each delta occurrence require a unique immediate base in the same pack under its encoded selector. This acyclic storage relation on occurrences is independent of native edges on objects and makes no assertion about Git’s internal copy selection. Require

$$
U=\varnothing,\quad \operatorname{dom}d=P,\quad E=F=D=L=d(P),\quad
H=A=I=X=\varnothing.
$$

Let $S$ be the original object-store file map keyed by exact relative paths with exact byte values. Let $K$ contain every authoritative loose file, pack and required per-pack index path, and $Z$ the admitted OC-023 paths. Require $K\cap Z=\varnothing$. For each applicable operational view with object-store map $W$ under the verified root correspondence, require $W|_K=S|_K$ and $\operatorname{dom}W\cap Z=\varnothing$. Forbid aliases, substitutes and further object access paths. Independently account for the entire remainder, including inert server metadata, under OC-021–022 and RC-010. The resulting occurrence correspondence is bijective, preserving container-relative extents, bytes, selectors, base links and $d$ even for overlapping ordinary and cruft packs. Every applicable stage must prove this relationship independently. Equal logical sets alone cannot establish it.

Files in $Z$ contribute to the original physical commitment but supply no occurrences or graph edges. An unsafe slot, missing required association or failed MTME check leaves an unresolved storage obligation in $U$. Arbitrary opaque contents in a qualified slot do not. Holding all else fixed, two structurally admitted stores differing only in excluded bytes have identical $P,d,L,E,F,D$, resolution candidates, native closure and scoped snapshot. Require fresh physical binding under DR-019 even then. Neither a timestamp nor exclusion of a sidecar subtracts any occurrence. At construction require absence of all OC-023 files from the actual destination before any projection.

Obtain $E$ from complete ordinary Git enumeration and $F$ from exact full-ID requests over the independently established $h_S(L)$. Require successful observations and exact agreement with the inspected frames under RC-010. Equality of counts, matching omissions or equality of incomplete observations cannot satisfy this predicate. Even an explained absence fails the initial profile. This is a per-input admission check. No finite fixture study establishes universal discovery completeness.

The only disposition function is the empty function. Both plan and manifest require the literal empty array. The explicit root set remains $B\subseteq L$ and $V_S=V_0=N(T\cup B)$. Ordinary additional roots may select objects unreachable from named refs. $L\setminus V_S$ can be nonempty even when $H$ is empty. For executable plans and accepted transformations additionally require
$$
0 < |V_S| = |N(T\cup B)| \le |L|.
$$
A proved empty inventory stops without migration. A nonempty inventory with empty selection requires correction. These remain distinct from an unknown set. Empty sequences, unborn endpoints, empty native signing domains and empty discovery fixtures retain their mathematical encodings. Resolution still uses every object in $L$. The general nonempty decision rules and their synthetic controls confer no initial-release permission.

For source format $a$ let $p$ be the AF-010 versioned application profile instantiated for source reading. Define
$$
C_p=\{x\in L:\operatorname{Conforms}_p(x,L)\},\qquad
V_S=N(T\cup B)\subseteq C_p\subseteq L.
$$
These are necessary admission conditions together with the physical equalities above. For each format and role the predicate requires a complete OC-020 derivation under scoped-codec version 2, an exact round trip under OC-002, every OC-005–008 occurrence and target predicate, and the OC-012–013 and OC-024 structural checks. In the output role require the unique OC-014 layout on each commit and tag. Structural membership does not assert feasibility of edits or validity, trust or authorization of signatures. A missing historical verification key can coexist with an established structure. An unknown required structure cannot establish membership. Selection, discovery and signing permission do not define it. Independently traverse every required occurrence before applying the subset test. A parse failure cannot create an empty outgoing list or certify a smaller domain. Neither $N(T\cup B)\cap C_p$ nor traversal restricted to $C_p$ defines scope. Establish membership positively on all of $V_S$ without requiring $L=C_p$ or computing all of $C_p$. DR-028 governs unrelated objects. Even a known defect remains in $V_R=L$.

## Native structural isomorphism

An accepted migration supplies bijections $F_V:V_S\to V_D$ and $F_E:E_S\to E_D$, collectively $F$, with

$$
\tau_D(F_V(x))=\tau_S(x),\qquad \lambda_D(F_E(e))=\lambda_S(e),
$$

$$
e:x\to y\quad\Longrightarrow\quad F(e):F(x)\to F(y).
$$

Equivalently, for each vertex, the full ordered list of native occurrences agrees when its local targets are mapped and its external occurrences are compared under the approved external correspondence. For each selected name $r$, the bijection on named refs relates it to the exact same name and kind, preserves its immediate symbolic target bytes and maps the terminal endpoint by $\widehat F_V$, with $\widehat F_V(x)=F_V(x)$ for scoped vertices and $\widehat F_V(\bot)=\bot$. The extension adds no native vertex or object mapping record. Administrative destination HEAD is outside the bijection if source HEAD was excluded. A detached administrative HEAD resolves to the image of the approved in-scope source commit. A symbolic administrative HEAD targets the approved local branch, existing in the mapped ref set or explicitly unborn. The original excluded HEAD does not generate roots. Its required admissibility is an initial snapshot evidence restriction under OC-016, independent of the native graph correspondence. Each blob $b$ additionally satisfies

$$
\operatorname{contents}(F(b))=\operatorname{contents}(b).
$$

For destination format and output role instantiate the bound profile as $p_D$. Require $\operatorname{Conforms}_{p_D}(F_V(x),V_D)$ independently for every $x\in V_S$. Apply the same output predicate to the proposed final frames with their translated targets before storage and to independently retrieved frames. Require equality of complete frames, not just identifiers. The pre-write check is an execution obligation. Transformation verification independently establishes the actual correspondence and output conformance without inferring the writer's behavior. At construction let $L_{\mathrm{destination}}$ be the logical projection of the complete independently validated destination physical census under the same occurrence, identity, dependency and discovery rules with destination hashes. Require
$$
L_{\mathrm{destination}}=F_V(V_S)=V_D.
$$
Compare frames as well as IDs. The complete ref table equals the mapped selected table augmented only by authorized administrative HEAD if excluded. Multiple validated copies change occurrence counts only. Snapshot v2 alone proves neither whole-store condition. Later $V_D$ denotes only the authenticated scoped comparison domain.

**Proof sketch.** The vertex map is checked for totality, uniqueness, and coverage against independently enumerated source and destination sets. At each vertex, preserved occurrence labels and positions pair its entire outgoing edge list with the outgoing list at the destination vertex. Each destination vertex is visited exactly once, so this pairing covers every destination edge exactly once. The endpoint and type checks make the inverse vertex and edge maps structure-preserving as well. Induction on path length gives preservation of native reachability, including ancestry and tree traversal. Direct byte comparison establishes blob equality. Tree payloads may change because their local and external identifiers use destination-format encodings.

The free category $\mathcal{P}(G)$ has vertices as objects, finite directed paths as morphisms, and empty paths as identities. For a path with edges $e_1,\ldots,e_n$ in traversal order, $\mathcal{P}(F)$ applies $F_E$ in that same order. Endpoints agree by incidence preservation. Empty paths map to empty paths, and concatenating source paths before applying the map yields the same ordered list as concatenating their images. Hence $\mathcal{P}(F)$ is a covariant functor preserving identities and composition. Applying the construction to the inverse graph map gives the inverse functor.

## Semantic graphs and construction dependencies

For the initial profile $V_R=L$, independently of discovery, reachability and disposition. Eligibility rules select occurrences and cannot filter matching objects by access or scope. Apply the declared recognition and eligibility policy to each occurrence. For an eligible OC-025 expression let $s$ be its original hexadecimal digits alone. With ASCII case-insensitive prefix relation $\preceq$, define

$$
C_R(s)=\{x\in V_R:s\preceq h_S(x)\},\qquad C_S(s)=C_R(s)\cap V_S.
$$

A full-width match is equality of native IDs and hence unique or absent under the admission invariant. For shorter tokens a member of $L\setminus V_S$ can change a singleton match in $V_S$ into a repository-wide ambiguity. This includes members of $X$ in the general model. Changing only dispositions leaves $C_R$ fixed for the same token and may change $C_S$ and the regions scanned.

Here $h_S$ denotes full lowercase source hex. Retain exactly occurrences with $C_S(s)\ne\varnothing$. All others remain silent unchanged bytes. Coverage counts complete eligible regions independently of retention. A key comprises source vertex, original field and half-open digit interval. Its containing expression also includes any qualifying prefix. For retained metadata occurrence $o$ let $A(o)$ mean $|C_R(s)|>1$, and $D(o)$ mean bare ASCII decimal digits shorter than $w$. For bare $o$ with original digit interval $[i,j)$ in region $R$, let $P(o)$ hold iff some $[a,b)\subseteq R$ spells ASCII case-insensitive SHA with $b=a+3$ and
$$
(b\le i\land i-b\le7)\lor(j\le a\land a-j\le7).
$$
For qualified occurrences take $P$ false without searching. The initial proposal is unresolved iff $A(o)\lor D(o)\lor P(o)$, retaining every true reason for review. Otherwise propose translation to the sole repository match. Only the final choice enters the construction relation. No proposal or proximity test applies to blobs or unretained text. Final approval binds a total function on retained metadata occurrences choosing preservation or a target in $C_S(s)$. Blob records carry neither decisions nor path contexts. Recompute from the complete inventory and final closure on every scope change.

Let $N_{uv}$ be the ordered native occurrences from $u$ to $v$. Let $T_{uv}$ be the set of retained metadata occurrence keys in $u$ assigned TRANSLATE to $v$. Use proposed decisions for review and the authorized function for construction. On $V_S$ form the simple scheduling relation
$$
u\to v \iff N_{uv}\ne\varnothing \lor T_{uv}\ne\varnothing .
$$
Keep the two supports separately. Every translation requires the actual completed $F_V(v)$ including when its rendered bytes equal the original expression. PRESERVE copies the expression without a correspondence claim for it. No blob, unselected candidate or external identifier adds an edge. Removing one translation removes its support only. The semantic edge vanishes exactly on removal of the last support. A coincident native prerequisite survives. Enumerate all SCCs and report every component of size greater than one and every singleton with a loop, with both internal support sets. No timestamp ordering or automatic edge removal.

**Proof sketch.** With a finite acyclic augmented graph, reverse topological order under this edge convention processes prerequisites first. At each step their translated IDs are available for serialization before the current object is signed and hashed. A nontrivial strongly connected component or a self-loop has no such ordering because at least one prerequisite would have to precede itself. Revising a choice requires fresh validation of all supports and renewed approval before use. Acyclicity establishes schedulability only, with no inference of intent, functional correctness or success of other gates. Native edges are mandatory. A native cycle is an unsupported or invalid structural input. The SCC check applies to the final approved plan, including edges introduced by selecting ambiguous candidates. Execution SHALL derive a valid order from that graph. Apply OC-025 to every translation in original coordinates. Compare the entire resulting byte sequence independently, including identity splices. Neither a final string nor a valid topological order proves a review procedure occurred.

## Provenance, collapse, and cryptographic assumptions

The approved serialization and signature profile must put the immediate source citation in the authenticated payload and allow unique extraction of the newly inserted citation at its designated position under OC-011. A preserved pre-subject block does not change that position or authenticate any earlier claim. For distinct in-scope commits or annotated tags of the same type, the algorithm-qualified source IDs differ. Their unsigned migration payloads therefore differ even if the historical signature bytes were their only original difference. A parseable signature envelope preserves this distinction through final serialization, without relying on signature randomness. Distinct blob payloads stay distinct. Under OC-005, lossless ordered entries uniquely determine each admitted tree payload, including distinct positions with shared targets. Distinct admitted trees differ in a preserved field or target. Injective object correspondence therefore implies injective tree payload transformation before hashing. Induction in construction order preserves differences in local targets if their destination IDs are distinct. For external entries the validated conversion must also preserve any distinction needed to keep scoped trees distinct. A non-injective external conversion that collapses two trees makes the plan or construction unacceptable. Different object types have distinct framed hash inputs.

Define collapse as identical destination framed bytes derived from distinct source vertices. A destination hash collision instead means distinct framed bytes assigned the same destination ID. Execution must assess candidate output before allowing identifier-based deduplication, and verification must check mapping cardinality and reconstruct the expected payload correspondence. If source storage supplies different bytes under the same declared ID, the source is unsuitable. Ordinary access to one version cannot detect an unavailable colliding version. A recomputed ID mismatch can indicate corruption, while a malformed object can hash to its declared ID. Classification requires evidence. Failures of serialization or comparison can also originate in the implementation.

Hash collision resistance supports the use of content identifiers and snapshot commitments as bindings. SHA-1 cannot be presumed collision-resistant against adversarial input. The SHA-512 snapshot commits separately to bytes and is subject to the security of SHA-512 and the integrity of the approved plan. Signature verification authenticates bytes under a public key. Interpreting the signature as authorization requires an externally established trust policy. Neither the migration date nor an earlier delimiter-shaped block independently establishes historical authenticity.

### Signature predicates

For each hop derive $S$ as the ordered historical signature occurrences from original scoped bytes under OC-012–013, with keys $(h_S(x),i)$ for zero-based ordinal $i$ within each object in source ID order. Independently check object coverage including unsigned objects. Require the AF-018 observations $O$ to be a total single-valued map on exactly these keys. Check observed structure, commitments, independent assessments, evidence and allowed replacement for each key under the original AF-029 bindings. Let $A_{inv}$ denote the AF-030 acknowledgment map. Require

$$
\operatorname{dom} A_{inv}=\{s\in S:O(s).\mathrm{validity}=\mathrm{INVALID}\land s\in R_{eligible}\}.
$$

Here $R_{eligible}$ contains only independently admissible REPLACE occurrences under AF-030 before acknowledgment. On drafts require the left domain to be a subset of the right, warning for every INVALID in either case. For every such key require the exact bound observation digest, disposition and authenticated permission. Evaluate the acknowledgment equation on eligible plans and verified migrations, not blocked proposals. An authorized adverse observation satisfies the historical handling predicate only if accurately established. For every required new signature independently require validity, trust and role authorization conjunctively. No historical observation supplies any of those predicates. The signed baseline statement is DR-014. Reassessment with other inputs produces a distinct observation and cannot overwrite $O$.

Let $G=\{x\in V_S:t(x)\in\{\mathrm{commit},\mathrm{tag}\}\}$ and let $k(x)$ be the actual verified signing key of the unique new signature on $F_V(x)$. Require AF-016 NONE exactly for $G=\varnothing$. Otherwise require SIGNED and $\{k(x):x\in G\}=\{k_G\}$ with $k_G$ identified by the authenticated native field. Independently require the actual manifest key $k_M$ to match the manifest field even for empty $G$. For each applicable role $r$ and actual key $k$ require $\operatorname{Selected}_{r}(k)$ under the bound AF-029 rules and exact authenticated purpose under DR-047. Neither equality nor inequality of $k_G$ and $k_M$ proves role authorization. Approval enters transformation truth. Attestation has a separate predicate required for initial completion.

## Source snapshot commitment

The initial implementation uses snapshot profile v2. For the source use the final explicit roots and final closure under DR-040. For the destination use their mapped images. The preceding draft v1 had only the domain, format and the three counted sequences below, with full-width IDs in all ref records. Its bytes and domain retain their old meaning. v2 adds an actual HEAD record and supports the admitted unresolved endpoint. Source and destination use the same v2 domain and encoding.

Let `u64` encode an unsigned 64-bit integer in big-endian order and `frame(b) = u64(len(b)) || b`. Encode every counted sequence as a `u64` count then its records. ASCII literals and lexicographic unsigned raw byte ordering apply. Reject overflow, duplicates in keyed sequences and out-of-profile values. Compute SHA-512 of the following concatenation.

1. `frame("git-crypto-migrate/snapshot/v2") || frame(format)`, with `sha1` or `sha256`.
2. Explicit additional roots sorted by raw ID, as a counted sequence of framed raw IDs.
3. Selected named refs sorted by exact name bytes, as a counted sequence of ref records.
4. Scoped object records sorted by raw ID, each consisting of the framed raw ID, framed ASCII type token and framed exact raw payload, as a counted sequence.
5. One uncounted ref record for the actual HEAD, whose name is literal ASCII `HEAD`.

A ref record concatenates the framed name, framed ASCII kind (`direct` or `symbolic`), framed raw resolved ID and framed immediate target name. The target frame is empty for direct refs. The resolved frame is empty only for unborn HEAD. All other resolved IDs use the exact width of the format. Symbolic target frame contents are mandatory and nonempty. If selected, HEAD occurs once in the selected sequence and its record SHALL equal the separate actual HEAD record. This duplication binds selected membership and actual state independently. A nonselected HEAD record contributes no native root and grants no object or target branch membership. Snapshot authentication of its state does not commit the excluded target's payload. Source snapshot consistency includes the actual source HEAD even when excluded. Manifest snapshot evidence binds the actual destination HEAD and authorization separately binds its intended disposition. No self-reference is introduced.

## Logical destination commitment

Let $D_0=(f,O_0,R_0,H_0)$ be the complete logical destination at construction. Here $f$ is its format, $O_0$ maps full IDs to (type, exact payload), $R_0$ is the effective named ref table excluding HEAD and $H_0$ is actual HEAD. Include every logical object regardless of reachability. Count equal validated copies once. Reject conflicting copies. Include every admitted effective name, immediate relationship and endpoint, independently of loose versus packed representation. Storage paths, compression, indexes, redundant copies, reflogs, configuration and acceleration files do not contribute to this logical value. They remain subject to all applicable access and construction gates. Current extra logical ref records including additional pseudorefs preclude exact equality.

Let $B_0$ be the mapped explicit roots and $b$ the selected-HEAD bit from authenticated scope. These are fixed migration annotations, not current Git fields. DR-043 and AF-017 require at construction that the domain of $O_0$ is exactly the mapping range and the unfiltered native closure from $B_0$ and the selected tips. $R_0$ contains exactly all non-HEAD mapped names. Independently check those equalities before sealing. Preserve $B_0$ even if some members are reachable by other paths.

Define $H(D_0)$ as SHA-512 of the preceding snapshot v2 **preimage** with the first framed domain replaced by `frame("git-crypto-migrate/logical-destination/v1")`. Use $f$, $B_0$, all of $R_0$ plus $H_0$ iff $b$, all records of $O_0$ and finally $H_0$ unconditionally, with the same order, counts and framing. Bind the repository identifier separately in the signed Snapshot. Retain the original snapshot v2 digest in parallel. Neither digest is a hash of the other. Type and exact payload commit every ordered native relationship, signature and byte occurrence under the bound codec. Require independent parsing and target checks.

In both VR-026 predicates require $O_0$ to satisfy output conformance on the actual retrieved frames with target resolution internal to $O_0$. Historical-state imposes no such language on later additions. Exact-state requires whole-population equality. Neither predicate re-evaluates original edits, source profiles or native signature authority. Use the ordered inline AF-032 inventory for later retrieval. Check unique IDs before indexing and exact type agreement. Stream framed bytes in canonical order with checked U64 counts and lengths, including empty sequences, validating successful end conditions. Partitioned external sorting, protected bounded spooling and repeated reads of stable input are permitted. For V require canonical sorted input and incremental JCS validation or equivalent bounded processing. Hash the complete report. No in-memory graph or concatenated payload buffer is required. On overflow, exhausted limits, unstable views or incomplete enumeration withhold success.

## Composition

Recompute scoped conformance under each bound input and output profile, the census and dispositions independently for each migration. Composition carries only the mapped scope. An earlier disposition conveys no authority at a later hop. For composable scopes, identify the intermediate codomain with the next domain by verified snapshot and object correspondence, including the named-ref and external-reference scope. Then

$$
F_{02}=F_{12}\circ F_{01}.
$$

Composition of bijections is bijective. Endpoint, type, and label preservation follows by applying the two preservation laws in order. Blob equality is transitive, and applying the two path functors edge by edge agrees with the functor for the composed graph map. Matching verified restrictions can be composed on their explicitly declared, compatible closed scopes. Unmatched scopes do not justify an end-to-end claim.

Each signed manifest authenticates one step under its own trust policy. Chaining those statements requires authenticating each link and checking the intermediate binding. Commit and tag blocks retain immediate citations and earlier block bytes. A composed mapping can be structurally equivalent to a direct mapping while the final serialized objects differ in signatures, dates, reference substitutions, or provenance.

## External and derived relationships

A Gitlink mapping relates an authenticated external source repository and commit to an authenticated destination repository and commit in the destination format. The relationship stays external even if the source ID also names a local vertex. The mapping must preserve each target distinction required to distinguish scoped tree serializations. A same-format mapping can still change the target ID.

Let $N_S$ relate an object to its note data as interpreted through a selected notes ref and its tree entry names and fanout. Structural notes support preserves the native closure and those names as bytes. Since the names can encode source IDs, $N_D$ need not relate $F_V(x)$ to the mapped note data for each pair in $N_S$. Preservation of $N_S$ under $F_V$ is outside the core invariants.

A future replacement policy can model replacements as a partial map $P_S$ from replaced objects to their substitutes. For an admitted scope covering the domain and image, preservation would require $P_D=F_V\circ P_S\circ F_V^{-1}$ on the mapped domain. This constrains a separate effective relation while $F_V$ still acts on the physical graph. ID-bearing replacement ref names require a specialized rule.

## Historical snapshots and subsequent remediation

$$
R_S\xrightarrow{F}R_D\xrightarrow{U}R_D^+.
$$

Here $F$ is verified migration of the source snapshot to the authenticated destination snapshot. $U$ is subsequent authorized remediation. It can create objects and move refs, and it leaves the verified historical objects intact. The isomorphism and content requirements constrain $F$. They impose no graph isomorphism on $U$. Functional equivalence is outside the invariants even immediately after $F$.

Independent exact transformation verification computes the scoped destination commitment from current selected refs, mapped roots, actual HEAD and scoped object bytes. Historical verification uses manifest-authenticated historical ref records, actual historical HEAD and mapped roots to enumerate the historical closure from available physical objects and recompute the same commitment. Current ref movement does not change those historical records. New objects outside the historical closure add no vertices to the historical comparison. Missing objects or mandatory evidence limit the resulting claims.

The scoped source commitment covers $V_S$. Historical claims about $C_R(s)$ additionally require authenticated evidence of the eligible resolution environment at planning time, sufficient to establish all relevant matches, including absence of further matches. Candidate lists alone do not establish completeness. The approved plan and signed manifest bind the applicable resolution evidence separately from the unchanged snapshot framing. The third commitment under AF-026 binds physical evidence and both closure classifications. Neither snapshot v2 nor the resolution projection distinguishes loss of an index or a second copy with the same logical inventory. Validation and execution SHALL independently recompute all three commitments and require strict equality to the authorized inputs. The operator SHALL maintain source quiescence from ingestion through the publicly checked DR-051 assertion or termination. Independent verification must recompute candidates against the original repository and compare the preserved inventory. Authenticating that inventory and checking the candidate sets leave historical capture completeness as a separate evidence requirement. Scanning an evolving source reports current candidates and cannot by itself establish the historical candidate sets.

## Transformation verification acceptance

### Proposition independent of the decision procedure

Fix a claim $q$ before evaluation. It specifies the construction, subsequent exact or historical objective, authorized scope, applicable specification, transformation, validation, verification, current access, resource, trust and authorization policies, and required historical coverage. Let $J$ denote the actual inputs identified by the claim, including source and destination states at the relevant observations, plan, approvals, manifest, referenced collections, external correspondences and public evidence. Neither the reported result nor the verifier's choice of what it managed to read defines $q$ or $J$.

Define $\Phi(q,J)$ as the conjunction of these facts under the preceding model and the admitted codec and policy contracts.

1. The exact plan is valid and authorized for these inputs. DR-048 nonemptiness and the required DR-049 original interpretation, physical and reference evidence hold over the complete original source under DR-052. Its bindings, required evidence, authorization signature, applicable native signatures, authenticated manifest and immediate provenance satisfy the applicable authenticity, consistency and external policy requirements. The AF-032 approval and manifest messages bind the actual inputs including the exact approval signature in the migration statement and the independently reconstructed logical destination commitment. The pre-attestation signature predicates above and AF-022 acyclic dependency closure hold. Historical authorship and other original signer assertions need not be true. Scope, unfiltered native closure, affirmative scoped source conformance, all three source commitments, recorded inventory equality, empty dispositions, resolution, ambiguity and dependency decisions satisfy the specified rules.
2. The actual correspondence recorded by the manifest is the required total bijection on the independently defined scopes. It preserves types, ordered labeled occurrences, endpoints, external correspondences, names, immediate targets, HEAD rules and blob bytes. Each mapped destination frame conforms independently and has the correct native identity and precisely an allowed serialization of its source under the approved edits, provenance and signature rules. Required diagnostics and coverage agree with the underlying facts. All applicable feature, composition and additional policy predicates hold.
3. The destination state so related is the current selected state at the construction or subsequent exact observation, or the authenticated reconstructed historical state for historical verification. Construction additionally satisfies DR-043 whole-store and complete ref equality and DR-049 absence of excluded files at that observation. Apply DR-036–037 and VR-024 across objectives. For each independent objective require original repository access and correspondence of the recorded inventory to the entire independently established original environment. Apply this recursively per hop and require compatible intermediate boundaries for composition. Authentication alone cannot establish that fact. Subsequent development is outside historical scope.

These are properties of the migration and evidence, independent of any result table. They exclude functional equivalence and assertions about unobserved execution. Failure to obtain evidence of a fact need not establish its negation.

### Soundness and positive completion

Apply DR-050 to each invocation through handoff. Failure of current protection precludes successful completion without by itself refuting the historical transformation. Let $C(i)$ be the partial function giving the completed conclusion handed off for invocation $i$ under AF-028. Let $B(i,q,J)$ mean its claim and input bindings match the independently requested claim and actual evaluated inputs. Under the trust assumptions below, require for every invocation on those intended inputs

$$
 C(i)=\mathrm{VERIFIED}\quad\Longrightarrow\quad B(i,q,J)\land\Phi(q,J).
$$

The same implication for the bound claim and proposition SHALL hold before the verifier emits any positive assertion, even if subsequent publication fails. A correct transformation can lack a completed report. The converse is not required. Rejection, indeterminacy or no result on a correct transformation is permissible when proof or resources are insufficient. Soundness is a design and qualification obligation, never an assumption that PASS labels are true.

Derive the finite mandatory criterion set $M$ from the specification and fully resolved external policy, independently of supplied results. For each $v\in M$ independently establish applicability $a(v)$ and its full instance domain from $q,J$. For the result records $R$, require this necessary gate

$$
 \operatorname{keys}_{\rm multi}(R)=[v:v\in M]\quad\land\quad
 \bigwedge_{v\in M}
 ((a(v)=1\land R_v=\mathrm{PASS})\lor
 (a(v)=0\land R_v=\mathrm{NOT\_APPLICABLE})).
$$

For each applicable $v$ let $D_v(q,J)$ be the independently derived finite domain of mandatory instances, with occurrence indices preserving multiplicity. Let $W_v$ be the completed evaluation witnesses, independent of the reported summary. Require

$$
 \operatorname{keys}_{\rm multi}(W_v)=[x:x\in D_v(q,J)]\quad\land\quad
 \forall x\in D_v(q,J),\ W_v[x]\text{ establishes the required predicate on }x.
$$

Include global obligations as singleton instances even for empty subdomains. Closure of enumeration is an additional proof obligation. Neither domain equality nor an empty universal quantification follows from interrupted enumeration.

The right-hand multiset in the result gate contains each ID once. Reject invalid records before indexing. Unknown applicability satisfies neither branch. PASS requires established truth on the entire applicable domain. Inapplicability requires affirmative justification. Empty domains require proof of emptiness and leave unconditional predicates intact. Qualification SHALL demonstrate that the underlying predicates together entail $\Phi$ and that the implementation establishes each predicate from the bound evidence. An internally consistent table alone cannot do this. The [acceptance mechanism](verification-requirements.md#positive-completion) further requires successful local gates, evidence finalization and invocation-specific delivery.

Assume the declared [trusted host boundary](platform-requirements.md#approved-boundary), faithful hardware, kernel, storage and communication semantics, integrity of the selected verifier and dependencies, protected external policies, keys and trust anchors, and the applicable cryptographic assumptions above. Assume a trustworthy OS and execution environment, correct operation within qualified dependency interfaces and operator control of environmental isolation, access to inputs, credentials and evidence, and source quiescence for the required interval. Require consistent captures, verified identities, protected input and output separation, exclusive construction and a trustworthy consumer enforcing the handoff. Inputs and migration assertions remain hostile. Compromise of the trusted base or undetectable hardware faults is outside the claim. Implementation defects, malformed data and observable resource failures are hazards to address. Resource availability and successful termination are not assumptions.

These premises condition the inference from actual execution and verification to $\Phi$. They do not change the definition of a correct transformation. A malicious repository might exploit an unknown defect and compromise even the independent verifier. No implication from equal snapshots, a VALID report or $\Phi$ to absence of transient execution violations is assumed. Lost required controls or detected violations in the current evaluation preclude success.

For a submitted plan $p$ and referenced collection byte streams $B$, evaluate validity against the AF-005 canonical identity of $p$ where defined and the exact ordered bindings to $B$. Expected values computed independently are comparisons only. VALIDATE has no write transition on $(p,B)$, even on failure. A separate PLAN revision must reestablish all bindings. This execution invariant is stronger than equality on return and is outside the transformation predicate. VR-019-01 still requires independent establishment of logical validity and approval.

### Distinct acceptance predicates

Write $S$ for the original repository, $P$ for the approved plan, $A$ for the authorization record, $M$ for the manifest and $V$ for the completed independent report. $H(S)$ denotes the ordered triple of SHA-512 commitments (snapshot v2, resolution inventory, physical inventory), with identity, format and selection bound in $P$. For artifacts $H(X)$ denotes the typed AF-007 identifier. For signatures $h$ hashes the exact detached bytes. The following lists express dependencies. Use the named, purpose-separated [AF-032 messages](artifact-formats.md#canonical-signed-commitments) for exact serialization.

$$
\begin{aligned}
a&=\operatorname{Sign}_{approval}(H(A),H(P),H(S)),\\
m&=\operatorname{Sign}_{migration}(H(M),h(a),H(D_0)),\\
v&=\operatorname{Sign}_{attestation}(H(V),h(a),h(m),Q_a,Q_m,C,q_{objective},H(D_0)).
\end{aligned}
$$

$Q_a$ and $Q_m$ affirm independent successful signature and authorization checks for the respective exact statements. $C$ must be VERIFIED. Verify each signature against its own role. $V$ binds the independently reconstructed state and both earlier signatures. Neither $v$ nor the result of signing $V$ enters that evaluation or $\Phi$. Successful ATTEST requires completed independent verification under the preceding gate, authorized generation, independent public checking and successful delivery. Initial completion requires successful validation, authorization, execution and construction verification for the same inputs, DR-051 continuity and successful initial ATTEST including delivery of $(V,a,m,v)$. No additional designation step follows. A later delivery error cannot invalidate a genuine independent result or establish completion.

For observed destination $D_t=(f_t,O_t,R_t,H_t)$ let $K$ be the keys of V's authenticated migrated inventory. Let $T$ require the AF-031 trust and signed construction checks over the supplied evidence. Let $L$ require actual stable safe destination access, format equality, full retrieval and validation of each member of $K$, agreement of types, closure and ordered structural relationships, and equality of **both** destination hashes recomputed with $O_t|_K$ and the authenticated original annotations, refs and HEAD. A restriction is undefined if any member is missing. Under the stated cryptographic and verifier trust assumptions require

$$
\begin{aligned}
\text{historical-state success}&\Rightarrow T\land L\land O_0\subseteq O_t,\\
\text{exact-state success}&\Rightarrow T\land L\land D_t=D_0.
\end{aligned}
$$

Inclusion compares complete keyed typed byte values. Exact requires independently closed current domains and recomputation from current refs, HEAD and the whole current population using the fixed annotations. Require fresh VR-026 delivery in either case. These are relying-party conclusions about observed bytes under a trusted verifier's historical assertion. Neither yields a new independent proof of $\Phi$, proof of prior delivery, physical lineage or continuous preservation. Different stores with identical required logical state cannot be distinguished by this construction.
