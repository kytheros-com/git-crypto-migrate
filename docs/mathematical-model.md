# Mathematical model

This model defines the correspondence required by the [design requirements](design-requirements.md) and measured by the [verification requirements](verification-requirements.md). The [artifact formats](artifact-formats.md) define interchange representations.

## Objects, edges, and names

For an object format $a$, write $p(x)$ for the raw payload of object $x$, $t(x)$ for its type, and $h_a(x)$ for its identifier. In Git's initial formats, the hash input is the ASCII type, a space, the ASCII decimal payload length, a NUL byte, and the payload. The payload is the uncompressed Git object data, with embedded identifiers, headers, and signatures as stored.

Let $G_a=(V_a,E_a,s_a,t_a,\tau_a,\lambda_a)$ be a finite directed typed multigraph. Its vertices $V_a$ are the distinct scoped objects, $s_a,t_a$ give edge endpoints, $\tau_a$ assigns vertex types, and $\lambda_a$ supplies edge kinds and labels. The selected named refs and any additional approved roots generate $V_a$ by native closure. A source identifier is admitted only if it identifies one well-formed object in scope. The verifier must check identifiers against the corresponding bytes.

| Origin | Native local edges and labels |
| --- | --- |
| Blob | None |
| Tree | One edge per local entry, labeled by its byte name, mode, and ordinal. Mode constrains the target type. |
| Commit | One tree edge and one edge per parent, labeled by parent ordinal starting at zero. |
| Annotated tag | One target edge, labeled by target kind and declared target type. The immediate target can itself be a tag. |

Parallel edge occurrences are distinct even when they share endpoints. Gitlinks are external entry occurrences with the same tree label fields and an external identifier. An explicit external correspondence is needed to compare their targets. Gitlink identifiers do not create local vertices, even when the same identifier appears in the local object database. Tree comparisons include both local and external entries in their original order.

Named refs form a separate table indexed by exact name bytes. A direct ref selects an immediate vertex. A symbolic ref selects an immediate name and resolves independently through an admitted, acyclic chain. The named-reference graph is separate from the native object graph. Selected names are closed under existing immediate symbolic targets. The only admitted unresolved endpoint is unborn HEAD pointing directly to an absent local branch. Represent that endpoint by $\bot$, outside the native vertex set. Only resolved selected refs and explicit roots generate the native scope, which may be empty. Lightweight tags are named refs in this table. Referenced annotated tags are vertices. Roots can be shared, and the object graph may contain disconnected components or histories with multiple parentless commits.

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

For each repository independently establish complete supported physical inspection and require

$$
U=\varnothing,\quad \operatorname{dom}d=P,\quad E=F=D=L=d(P),\quad
H=A=I=X=\varnothing.
$$

Obtain $E$ from complete ordinary Git enumeration and $F$ from exact full-ID requests over the independently established $h_S(L)$. Require successful observations and exact agreement with the inspected frames under RC-010. Equality of counts, matching omissions or equality of incomplete observations cannot satisfy this predicate. Even an explained absence fails the initial profile. This is a per-input admission check. No finite fixture study establishes universal discovery completeness.

The only disposition function is the empty function. Both plan and manifest require the literal empty array. The explicit root set remains $B\subseteq L$ and $V_S=V_0=N(T\cup B)$. Ordinary additional roots may select objects unreachable from named refs. $L\setminus V_S$ can be nonempty even when $H$ is empty. In particular an empty migration scope does not imply an empty inventory. Resolution still uses every object in $L$. The general nonempty decision rules and their synthetic controls confer no initial-release permission.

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

**Proof sketch.** The vertex map is checked for totality, uniqueness, and coverage against independently enumerated source and destination sets. At each vertex, preserved occurrence labels and positions pair its entire outgoing edge list with the outgoing list at the destination vertex. Each destination vertex is visited exactly once, so this pairing covers every destination edge exactly once. The endpoint and type checks make the inverse vertex and edge maps structure-preserving as well. Induction on path length gives preservation of native reachability, including ancestry and tree traversal. Direct byte comparison establishes blob equality. Tree payloads may change because their local and external identifiers use destination-format encodings.

The free category $\mathcal{P}(G)$ has vertices as objects, finite directed paths as morphisms, and empty paths as identities. For a path with edges $e_1,\ldots,e_n$ in traversal order, $\mathcal{P}(F)$ applies $F_E$ in that same order. Endpoints agree by incidence preservation. Empty paths map to empty paths, and concatenating source paths before applying the map yields the same ordered list as concatenating their images. Hence $\mathcal{P}(F)$ is a covariant functor preserving identities and composition. Applying the construction to the inverse graph map gives the inverse functor.

## Semantic graphs and construction dependencies

For the initial profile $V_R=L$, independently of discovery, reachability and disposition. Eligibility rules select occurrences and cannot filter matching objects by access or scope. Apply the declared recognition and eligibility policy to each occurrence. For a recognized token $s$, with case-insensitive prefix relation $\preceq$, define

$$
C_R(s)=\{x\in V_R:s\preceq h_S(x)\},\qquad C_S(s)=C_R(s)\cap V_S.
$$

A full-width match is equality of native IDs and hence unique or absent under the admission invariant. For shorter tokens a member of $L\setminus V_S$ can change a singleton match in $V_S$ into a repository-wide ambiguity. This includes members of $X$ in the general model. Changing only dispositions leaves $C_R$ fixed for the same token and may change $C_S$ and the regions scanned.

Here $h_S$ is the source identifier function. Retain an individual recognition record if and only if $C_S(s)\ne\varnothing$. When it is empty, preserve the text by policy and omit both the recognition and decision record for that occurrence. Scan coverage is determined over applicable original regions independently of which records are retained. If both sets are singletons, propose translation for metadata, subject to review. Otherwise, a nonempty $C_S(s)$ and multiple repository-wide matches make the occurrence ambiguous. Metadata review can select an in-scope target or preserve the text. Blob occurrences remain diagnostic. Both the reviewed candidate sets and the decision are evidence. Scope expansion changes $V_S$ and requires revalidation of closure, candidate membership and dependencies.

Metadata and blob occurrence graphs can represent selected or diagnostically resolved in-scope targets. An edge label identifies the field or blob and byte range. Ambiguous occurrences retain their candidate sets in the evidence, including out-of-scope matches. Preserved text contributes no dependency. Blob findings can attach several path contexts to one occurrence and contribute no dependencies.

Define the augmented dependency graph on $V_S$ with arrows from each dependent to its prerequisite. It contains every native local edge and an edge for each approved metadata substitution requiring the target's completed destination ID. Preserved citations and blob findings impose no construction order. External mappings must be supplied as validated inputs before construction.

**Proof sketch.** With a finite acyclic augmented graph, reverse topological order under this edge convention processes prerequisites first. At each step their translated IDs are available for serialization before the current object is signed and hashed. A nontrivial strongly connected component or a self-loop has no such ordering because at least one prerequisite would have to precede itself. Removing a semantic edge requires approved preservation of its text. Native edges are mandatory. A native cycle is an unsupported or invalid structural input. The SCC check applies to the final approved plan, including edges introduced by selecting ambiguous candidates. Execution SHALL derive a valid order from that graph. Each initial semantic replacement SHALL use the full destination identifier.

## Provenance, collapse, and cryptographic assumptions

The approved serialization and signature profile must put the immediate source citation in the authenticated payload and allow unique extraction of the newly inserted citation at its designated position under OC-011. A preserved pre-subject block does not change that position or authenticate any earlier claim. For distinct in-scope commits or annotated tags of the same type, the algorithm-qualified source IDs differ. Their unsigned migration payloads therefore differ even if the historical signature bytes were their only original difference. A parseable signature envelope preserves this distinction through final serialization, without relying on signature randomness. Distinct blob payloads stay distinct. Under OC-005, lossless ordered entries uniquely determine each admitted tree payload, including noncanonical spellings and repeated names. Distinct admitted trees differ in a preserved field or target. Injective object correspondence therefore implies injective tree payload transformation before hashing. Induction in construction order preserves differences in local targets if their destination IDs are distinct. For external entries the validated conversion must also preserve any distinction needed to keep scoped trees distinct. A non-injective external conversion that collapses two trees makes the plan or construction unacceptable. Different object types have distinct framed hash inputs.

Define collapse as identical destination framed bytes derived from distinct source vertices. A destination hash collision instead means distinct framed bytes assigned the same destination ID. Execution must assess candidate output before allowing identifier-based deduplication, and verification must check mapping cardinality and reconstruct the expected payload correspondence. If source storage supplies different bytes under the same declared ID, the source is unsuitable. Ordinary access to one version cannot detect an unavailable colliding version. A recomputed ID mismatch can indicate corruption, while a malformed object can hash to its declared ID. Classification requires evidence. Failures of serialization or comparison can also originate in the implementation.

Hash collision resistance supports the use of content identifiers and snapshot commitments as bindings. SHA-1 cannot be presumed collision-resistant against adversarial input. The SHA-512 snapshot commits separately to bytes and is subject to the security of SHA-512 and the integrity of the approved plan. Signature verification authenticates bytes under a public key. Interpreting the signature as authorization requires an externally established trust policy. Neither the migration date nor an earlier delimiter-shaped block independently establishes historical authenticity.

## Source snapshot commitment

The initial implementation uses snapshot profile v2. For the source use the final explicit roots and final closure under DR-040. For the destination use their mapped images. The preceding draft v1 had only the domain, format and the three counted sequences below, with full-width IDs in all ref records. Its bytes and domain retain their old meaning. v2 adds an actual HEAD record and supports the admitted unresolved endpoint. Source and destination use the same v2 domain and encoding.

Let `u64` encode an unsigned 64-bit integer in big-endian order and `frame(b) = u64(len(b)) || b`. Encode every counted sequence as a `u64` count then its records. ASCII literals and lexicographic unsigned raw byte ordering apply. Reject overflow, duplicates in keyed sequences and out-of-profile values. Compute SHA-512 of the following concatenation.

1. `frame("git-crypto-migrate/snapshot/v2") || frame(format)`, with `sha1` or `sha256`.
2. Explicit additional roots sorted by raw ID, as a counted sequence of framed raw IDs.
3. Selected named refs sorted by exact name bytes, as a counted sequence of ref records.
4. Scoped object records sorted by raw ID, each consisting of the framed raw ID, framed ASCII type token and framed exact raw payload, as a counted sequence.
5. One uncounted ref record for the actual HEAD, whose name is literal ASCII `HEAD`.

A ref record concatenates the framed name, framed ASCII kind (`direct` or `symbolic`), framed raw resolved ID and framed immediate target name. The target frame is empty for direct refs. The resolved frame is empty only for unborn HEAD. All other resolved IDs use the exact width of the format. Symbolic target frame contents are mandatory and nonempty. If selected, HEAD occurs once in the selected sequence and its record SHALL equal the separate actual HEAD record. This duplication binds selected membership and actual state independently. A nonselected HEAD record contributes no native root and grants no object or target branch membership. Snapshot authentication of its state does not commit the excluded target's payload. Source snapshot consistency includes the actual source HEAD even when excluded. Manifest snapshot evidence binds the actual destination HEAD and authorization separately binds its intended disposition. No self-reference is introduced.

## Composition

Recompute the census and dispositions independently for each migration. Composition carries only the mapped scope. An earlier disposition conveys no authority at a later hop. For composable scopes, identify the intermediate codomain with the next domain by verified snapshot and object correspondence, including the named-ref and external-reference scope. Then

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

Exact verification computes the destination commitment from current selected refs, mapped roots, actual HEAD and scoped object bytes. Historical verification uses manifest-authenticated historical ref records, actual historical HEAD and mapped roots to enumerate the historical closure from available physical objects and recompute the same commitment. Current ref movement does not change those historical records. New objects outside the historical closure add no vertices to the historical comparison. Missing objects or mandatory evidence limit the resulting claims.

The scoped source commitment covers $V_S$. Historical claims about $C_R(s)$ additionally require authenticated evidence of the eligible resolution environment at planning time, sufficient to establish all relevant matches, including absence of further matches. Candidate lists alone do not establish completeness. The approved plan and signed manifest bind the applicable resolution evidence separately from the unchanged snapshot framing. The third commitment under AF-026 binds physical evidence and both closure classifications. Neither snapshot v2 nor the resolution projection distinguishes loss of an index or a second copy with the same logical inventory. Validation and execution SHALL independently recompute all three commitments and require strict equality to the authorized inputs. The operator SHALL maintain source quiescence from ingestion through execution. Historical verification can recompute candidates relative to a preserved inventory. Authenticating that inventory and checking the candidate sets leave historical capture completeness as a separate evidence requirement. Scanning an evolving source reports current candidates and cannot by itself establish the historical candidate sets.

## Transformation verification acceptance

Let $\mathcal V_T$ be the complete set of mandatory transformation criteria for the applicable specification and verification policy. Let $E$ be the available repositories, artifacts and public evidence, and let $\mathcal A_T\subseteq\mathcal V_T$ be the subset independently established to apply to the declared objective and scope. Each result $\rho_E(v)$ uses PASS, FAIL, INDETERMINATE, or NOT_APPLICABLE.

$$
\operatorname{Verified}(E)
\iff
\left(
\bigwedge_{v\in\mathcal A_T}
\rho_E(v)=\mathrm{PASS}
\right)
\land
\operatorname{CompleteAndJustified}(E).
$$

$\operatorname{CompleteAndJustified}(E)$ requires the verifier to derive $\mathcal V_T$ from the specification and applicable external policy, independently establish applicability for every criterion, and produce exactly one result for each criterion in $\mathcal V_T$. Each criterion outside $\mathcal A_T$ SHALL receive NOT_APPLICABLE with independent evidence and an explicit justification. The unconditional criteria, including canonical bindings, recorded inventory reconciliation, disposition coverage and plan authorization, SHALL remain applicable even for an admitted empty object scope. Omitted or duplicate results, unresolved applicability, and unjustified inapplicability prevent success.

An established applicable mandatory failure yields NOT_VERIFIED for a completed evaluation. Without such a failure, missing evidence or incomplete or unresolved results yield INDETERMINATE. An internal or operational error preventing completion yields OPERATIONAL_ERROR with any established results retained. VERIFIED covers only the transformation for the declared exact or historical objective. Qualification and operational findings do not determine this predicate. The verifier can establish it without the original migration executable when the required evidence and specifications remain available.
