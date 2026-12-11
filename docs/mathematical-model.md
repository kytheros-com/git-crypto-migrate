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

Named refs form a separate table indexed by exact name bytes. A direct ref selects an immediate vertex. A symbolic ref selects a name and resolves to a vertex through an admitted, acyclic chain. Lightweight tags are named refs in this table. Referenced annotated tags are vertices. Roots can be shared, and the object graph may contain disconnected components or histories with multiple parentless commits.

## Native structural isomorphism

An accepted migration supplies bijections $F_V:V_S\to V_D$ and $F_E:E_S\to E_D$, collectively $F$, with

$$
\tau_D(F_V(x))=\tau_S(x),\qquad \lambda_D(F_E(e))=\lambda_S(e),
$$

$$
e:x\to y\quad\Longrightarrow\quad F(e):F(x)\to F(y).
$$

Equivalently, for each vertex, the full ordered list of native occurrences agrees when its local targets are mapped and its external occurrences are compared under the approved external correspondence. For a named ref $r$ resolving to $x$, the destination preserves $r$ and its kind and resolves it to $F(x)$. Symbolic target names are preserved. Each blob $b$ additionally satisfies

$$
\operatorname{contents}(F(b))=\operatorname{contents}(b).
$$

**Proof sketch.** The vertex map is checked for totality, uniqueness, and coverage against independently enumerated source and destination sets. At each vertex, preserved occurrence labels and positions pair its entire outgoing edge list with the outgoing list at the destination vertex. Each destination vertex is visited exactly once, so this pairing covers every destination edge exactly once. The endpoint and type checks make the inverse vertex and edge maps structure-preserving as well. Induction on path length gives preservation of native reachability, including ancestry and tree traversal. Direct byte comparison establishes blob equality. Tree payloads may change because their local and external identifiers use destination-format encodings.

The free category $\mathcal{P}(G)$ has vertices as objects, finite directed paths as morphisms, and empty paths as identities. For a path with edges $e_1,\ldots,e_n$ in traversal order, $\mathcal{P}(F)$ applies $F_E$ in that same order. Endpoints agree by incidence preservation. Empty paths map to empty paths, and concatenating source paths before applying the map yields the same ordered list as concatenating their images. Hence $\mathcal{P}(F)$ is a covariant functor preserving identities and composition. Applying the construction to the inverse graph map gives the inverse functor.

## Semantic graphs and construction dependencies

Let $V_R$ be the eligible, locally accessible resolution domain and $V_S$ the migration domain, with $V_S\subseteq V_R$. Apply the declared recognition and eligibility policy to each occurrence. For a recognized token $s$, with case-insensitive prefix relation $\preceq$, define

$$
C_R(s)=\{x\in V_R:s\preceq h_S(x)\},\qquad C_S(s)=C_R(s)\cap V_S.
$$

Here $h_S$ is the source identifier function. Retain an individual recognition record if and only if $C_S(s)\ne\varnothing$. When it is empty, preserve the text by policy and omit both the recognition and decision record for that occurrence. Scan coverage is determined over applicable original regions independently of which records are retained. If both sets are singletons, propose translation for metadata, subject to review. Otherwise, a nonempty $C_S(s)$ and multiple repository-wide matches make the occurrence ambiguous. Metadata review can select an in-scope target or preserve the text. Blob occurrences remain diagnostic. Both the reviewed candidate sets and the decision are evidence. Scope expansion changes $V_S$ and requires revalidation of closure, candidate membership and dependencies.

Metadata and blob occurrence graphs can represent selected or diagnostically resolved in-scope targets. An edge label identifies the field or blob and byte range. Ambiguous occurrences retain their candidate sets in the evidence, including out-of-scope matches. Preserved text contributes no dependency. Blob findings can attach several path contexts to one occurrence and contribute no dependencies.

Define the augmented dependency graph on $V_S$ with arrows from each dependent to its prerequisite. It contains every native local edge and an edge for each approved metadata substitution requiring the target's completed destination ID. Preserved citations and blob findings impose no construction order. External mappings must be supplied as validated inputs before construction.

**Proof sketch.** With a finite acyclic augmented graph, reverse topological order under this edge convention processes prerequisites first. At each step their translated IDs are available for serialization before the current object is signed and hashed. A nontrivial strongly connected component or a self-loop has no such ordering because at least one prerequisite would have to precede itself. Removing a semantic edge requires approved preservation of its text. Native edges are mandatory. A native cycle is an unsupported or invalid structural input. The SCC check applies to the final approved plan, including edges introduced by selecting ambiguous candidates. Execution SHALL derive a valid order from that graph. Each initial semantic replacement SHALL use the full destination identifier.

## Provenance, collapse, and cryptographic assumptions

The approved serialization and signature profile must put the immediate source citation in the authenticated payload and allow unique extraction of the newly inserted citation at its designated position. For distinct in-scope commits or annotated tags of the same type, the algorithm-qualified source IDs differ. Their unsigned migration payloads therefore differ even if the historical signature bytes were their only original difference. A parseable signature envelope preserves this distinction through final serialization, without relying on signature randomness. Distinct blob payloads stay distinct. For tree layouts in which parsed ordered entries uniquely determine the source payload, distinct admitted trees must differ in a preserved field or target. Any additional admitted layout must account for serialization distinctions or be rejected if translation collapses distinct trees. Induction in construction order preserves differences in local targets if their destination IDs are distinct. For external entries the validated conversion must also preserve any distinction needed to keep scoped trees distinct. A non-injective external conversion that collapses two trees makes the plan or construction unacceptable. Different object types have distinct framed hash inputs.

Define collapse as identical destination framed bytes derived from distinct source vertices. A destination hash collision instead means distinct framed bytes assigned the same destination ID. Execution must assess candidate output before allowing identifier-based deduplication, and verification must check mapping cardinality and reconstruct the expected payload correspondence. If source storage supplies different bytes under the same declared ID, the source is unsuitable. Ordinary access to one version cannot detect an unavailable colliding version. A recomputed ID mismatch can indicate corruption, while a malformed object can hash to its declared ID. Classification requires evidence. Failures of serialization or comparison can also originate in the implementation.

Hash collision resistance supports the use of content identifiers and snapshot commitments as bindings. SHA-1 cannot be presumed collision-resistant against adversarial input. The SHA-512 snapshot commits separately to bytes and is subject to the security of SHA-512 and the integrity of the approved plan. Signature verification authenticates bytes under a public key. Interpreting the signature as authorization requires an externally established trust policy. Neither the migration date nor an earlier delimiter-shaped block independently establishes historical authenticity.

## Source snapshot commitment

The initial commitment profile uses the following byte encoding. `u64` is an unsigned 64-bit integer in big-endian order. `frame(b)` is `u64(len(b))` followed by the exact bytes of `b`. A sequence is a count encoded as `u64` followed by that many records. All literal tokens are ASCII. Ordering is lexicographic over unsigned raw bytes. Input above a representable length or count, duplicates in a keyed sequence, and values outside the profile are rejected.

Hash the concatenation below with SHA-512.

1. `frame("git-crypto-migrate/snapshot/v1")` and `frame(format)`, with `sha1` or `sha256` for the initial profile.
2. A sequence of explicit additional root IDs sorted by raw ID, each record containing the framed raw ID.
3. A sequence of named-ref records sorted by exact name bytes. Each record contains the framed name, framed kind (`direct` or `symbolic`), framed raw resolved ID, and framed target name. The target name is empty for direct refs and mandatory for symbolic refs.
4. A sequence of object records sorted by raw ID. Each record contains the framed raw ID, framed type token (`blob`, `tree`, `commit`, or `tag`), and framed raw payload. The payload frame includes its byte length.

The scope is bound by the selected names, explicit roots, and exact object sequence. Closure and completeness are separately checked. Repository identity and recognition policy belong in the approved plan alongside the digest. The destination uses the same commitment profile over mapped roots, refs, and objects. The separately signed manifest binds that digest to the declared destination identity. Keeping the manifest outside the committed object set avoids a dependency on its own bytes. A commitment can authenticate a supplied snapshot through the signed manifest. Recomputing it and comparing source and destination still requires the underlying input data.

## Composition

For composable scopes, identify the intermediate codomain with the next domain by verified snapshot and object correspondence, including the named-ref and external-reference scope. Then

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

Exact verification computes the scoped destination commitment from current selected refs and mapped roots. Historical verification uses manifest-authenticated historical ref records and mapped roots to enumerate the historical closure from available physical objects and recompute the same commitment. Current ref movement does not change those historical records. New objects outside the historical closure add no vertices to the historical comparison. Missing objects or mandatory evidence limit the resulting claims.

The scoped source commitment covers $V_S$. Historical claims about $C_R(s)$ additionally require authenticated evidence of the eligible resolution environment at planning time, sufficient to establish all relevant matches, including absence of further matches. Candidate lists alone do not establish completeness. The approved plan and signed manifest bind the applicable resolution evidence separately from the unchanged snapshot framing. Validation and execution SHALL recompute the scoped snapshot and resolution inventory commitments and require strict equality. The operator SHALL maintain source quiescence from ingestion through execution. Historical verification can recompute candidates relative to a preserved inventory. Authenticating that inventory and checking the candidate sets leave historical capture completeness as a separate evidence requirement. Scanning an evolving source reports current candidates and cannot by itself establish the historical candidate sets.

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

$\operatorname{CompleteAndJustified}(E)$ requires the verifier to derive $\mathcal V_T$ from the specification and applicable external policy, independently establish applicability for every criterion, and produce exactly one result for each criterion in $\mathcal V_T$. Each criterion outside $\mathcal A_T$ SHALL receive NOT_APPLICABLE with independent evidence and an explicit justification. The unconditional criteria, including canonical bindings and plan authorization, SHALL remain applicable even for an admitted empty object scope. Omitted or duplicate results, unresolved applicability, and unjustified inapplicability prevent success.

An established applicable mandatory failure yields NOT_VERIFIED for a completed evaluation. Without such a failure, missing evidence or incomplete or unresolved results yield INDETERMINATE. An internal or operational error preventing completion yields OPERATIONAL_ERROR with any established results retained. VERIFIED covers only the transformation for the declared exact or historical objective. Qualification and operational findings do not determine this predicate. The verifier can establish it without the original migration executable when the required evidence and specifications remain available.
