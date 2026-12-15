# Ontology namespace registration preparation

The namespace remains **registration-planned**. This directory prepares the
existing seven ontology exports and a redirect proposal for review. It does
not register the namespace, approve ontology semantics or publish a document.

```bash
python scripts/prepare_ontology_registration.py \
  --root . --output artifacts/t03-namespace-proposal
```

The command creates a fresh output directory containing:

| Path | Purpose |
| --- | --- |
| `target/ontology.jsonld` | One JSON-LD document containing the seven unchanged existing exports as named graphs. This stays on the project's eventual content host. |
| `registration/ids/pelicanbench/.htaccess.template` | Two proposed redirects with an explicit unresolved document target. |
| `registration/ids/pelicanbench/README.md` | Brief identifier and maintainer information. |
| `manifest.json` | Source/export hashes, output hashes, route traces and the remaining acceptance requirements. |

The target document contains the existing generated identifiers and feature
tiers. No canonical source, shape, task or namespace-policy file is rewritten.
The manifest binds the current repository licence but does not claim an
additional licence review has occurred.

## Resolver proposal

The identifier root uses a 302 redirect to the project repository. The existing
`ontology` namespace and its term paths use a 303 redirect to the document
about those terms. The target placeholder must be replaced with a reviewed,
versioned HTTPS document URL before submission. No target host or new hosting
service has been activated.

The local check traces the two plain patterns against the root, namespace and
every existing exported identifier. It checks relative paths and compact
redirect flags. It does not execute Apache or model content negotiation,
query-string handling, encoded-path handling or the service's full configuration.
Neither Apache nor a container runtime was available in the preparation
environment; their absence remains explicit in the manifest.

## Work needed before registration

1. Review the document's licence, target and version policy. Preserve the exact
   approved document bytes and identify the version to which the namespace
   will point. Existing strings such as `normative-v1` in source files are not
   evidence that the scientific release gates have been met.
2. Host the approved document and verify HTTPS, exact content hashes and the
   `application/ld+json` response type. A GitHub `blob` page is not a data
   endpoint. A raw file returned as `text/plain` has not passed the media-type
   requirement merely because its body is JSON-LD.
3. Replace the placeholder and rename `.htaccess.template` to `.htaccess`.
   The current upstream layout is `ids/pelicanbench/`. Only `.htaccess` and
   the brief README belong in the w3id repository; keep the ontology document
   outside it.
4. Run the upstream checker and exercise the rules against real Apache. Retain
   root, namespace, term, unrelated-path and representative request-header
   responses. This package has not run those checks or submitted an upstream PR.
5. After an authorized submission is merged, verify the public resolver from
   an independent environment. Record the upstream commit and responses before
   changing `namespace_status` or `registration_evidence`.

Expert feature-tier approval, empirical human annotation agreement and
independent operational acceptance remain separate T03 requirements. Agent
generation and route traces cannot provide that evidence.

## Primary guidance used

- [w3id agent instructions](https://github.com/perma-id/w3id.org/blob/master/AGENTS.md)
- [Service scope](https://github.com/perma-id/w3id.org/blob/master/docs/overview/scope.md)
- [Creating an identifier](https://github.com/perma-id/w3id.org/blob/master/docs/guides/create-an-id.md)
- [Rewrite rules](https://github.com/perma-id/w3id.org/blob/master/docs/guides/htaccess.md)
- [Content negotiation and media types](https://github.com/perma-id/w3id.org/blob/master/docs/guides/content-negotiation.md)

Read on 15 December 2026. Both the fork and upstream returned 404 for
`ids/pelicanbench` at that check; recheck before any later submission.
