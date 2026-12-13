<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.

## What Lovable manages

Rules outside this block are the project's own. Change the pieces below in
Lovable, not by hand. With the [Lovable MCP](https://mcp.lovable.dev)
connected, `send_message` asks Lovable to do it; otherwise ask the user to
use the editor.

- **Database.** Do not add or edit `supabase/migrations/` or `drizzle/`.
  Ask Lovable to change the schema.
- **Generated files.** Do not edit a file whose header says it is automatically
  generated.
- **AI gateway.** Keep model calls on Lovable's gateway, and keep
  `LOVABLE_API_KEY` out of browser code.
- **Connectors.** Lovable provides native connectors. `list_connectors` shows
  which are enabled; `get_connector_setup_url` only returns the dashboard link. When a
  connector is enabled, calls go through the connector gateway and need
  `LOVABLE_API_KEY`. When Lovable does not provide one, users can bring their
  own key and store it in Secrets.
- **Secrets.** Lovable manages them. Do not put secret values in the repo.
<!-- LOVABLE:END -->


## Imported application
- Exotic Notes Beta imports retain offline metadata, fixed lazy snapshots and provider-page-only actions without proxy expansion; standalone authorized exports may copy exact sitemap-listed file URLs via the harvester's explicit opt-in, never requesting file endpoints, so redistribution permission does not alter app access.
- TutorView exports use the read-only resumable offline harvester, retain source-native classes and provider-returned URLs, and never derive or test gated media links; metadata access does not establish download permission.
- TutorView Beta uses fixed per-class lazy JSON snapshots imported with scripts/import-tutorview-beta.py and provider-page-only actions, so metadata never grants file access or expands the proxy allowlist.
- Beta link audits use the read-only, resumable offline health checker; require repeated 404/410 for missing reports and keep access/transient failures separate to avoid unsafe pruning.
- Preserve the repository application's routes, shared library/Fresh TV/radio shell, styles, and public catalogs; the user requested the app, not GitHub's page.
- Keep target TanStack and platform configuration versions unchanged when merging source dependencies, to retain hosting compatibility.
- Import immutable international station snapshots through real, size-bounded JSON modules instead of custom virtual Vite modules, because the preview SSR resolver does not support those virtual modules.
- Keep existing external media providers and public catalog endpoints; record unavailable provider credentials and publishing cutover separately from code import.

- Live TV and radio groupings (genre, continent) live in src/lib/live/continents.ts plus the cached shelf builders in live-tv.ts and live-stations.ts, so home shelves and filters share one definition.
- Selecting a TV channel pushes a history entry while filter typing replaces it, so Back behaves like a normal page change.

- Section theme resolution lives in src/lib/theme.ts; share defaults across bootstrap and navigation, and ignore effects from outgoing sections retained by router suspense so they cannot overwrite the incoming theme.
- Catalog append loading uses the shared FeedLoading status; keep it visible at the append point while requests are pending so scrolling does not appear stalled.
- Movie download links use the currently selected catalog release and the original provider; never buffer whole movies in the browser or add an unrestricted media proxy.
- Live stations resolve as the `live-radio` artist built in src/lib/music/live-radio-artist.ts, and catalog reads treat any 4xx as a missing record, so station pages never depend on an on-disk artist file.
- Search pages include live stations and TV channels via searchStations/searchLiveTvChannels, ranked by src/lib/live/rank.ts, so search and the live directories share one match rule.
- Homepage number cards use the shared PlatformStats component with visibility-triggered, reduced-motion-aware animation; TV totals use compact catalog summaries rather than downloading full catalogs.
- Radio station artwork uses public catalog URLs; archive invalid foreign-project pointers outside src/public in .lovable/imported-asset-pointers so publishing never downloads them or deletes another project's assets. International catalogs use the bundled snapshot modules, not the archived pointers.
- Standalone media rewriting leaves absolute third-party asset URLs unchanged when no project pointer owns their path; provider sites can use the same URL shape.
- Verify GitHub Pages exports in an isolated copy without DEV_SERVER__PROJECT_PATH or LOVABLE_SANDBOX; preview-only prerender settings disable redirects and are not representative of GitHub Actions.
- Keep Radio entry pages and stats destinations in githubPagesPaths, including the sitemap-listed live directory; Pages has no SSR fallback for missing exported pages.
- New Documents (Beta) lives in src/data/new-documents (one JSON per category) and /new-documents/$category, reusing the shared listing; keep non-video resources separate; approved YouTube lessons appear in Fresh TV.
- Readers and whole-file downloads of CORS-blocked public library documents use /api/public/test-document via testDocumentPreviewUrl; restrict hosts, paths and file formats so it never becomes an open proxy. Resolve PDF reader URLs against the parent page before loading PDF.js, because srcDoc has an about:srcdoc location.
- Recognise Google file links through the shared google-documents parser for listings, previews and downloads; use provider iframe previews and browser download/export links rather than fetching Google interstitials or bypassing access permissions.
- Use the shared document MIME map and final URL/Content-Disposition for streamed files and download blobs; allowlisted library non-PDF files use download/open controls instead of unreliable external embeds.
- Validate every library redirect with the same host/path allowlist; resolve extensionless Sharebility links through HEAD metadata, so PDF readers and filenames use the actual file without opening a general proxy.
- Beta listings include validated YouTube lessons and Sharebility download-manager links; Google usercontent uses provider access controls rather than proxy fetching.

- Educational videos use a deduplicated validated snapshot generated from Beta resources and the frozen Glorious catalog, dedicated Fresh TV collection/detail routes, and shared LandscapeCard/MoviePlayer components, so documents and movie IDs remain unchanged. Keep curriculum assignments as level/class/subject/topic tuples per video and match filters against one tuple to prevent false combinations across duplicate source entries; collection filters live in URL search and reset downstream selections.
- Beta site grouping: src/lib/beta-sites.ts is the one host-to-site map; site pages use `/new-documents/<site>--<category>` keys filtered in new-documents.ts, and the Beta menu branch is regenerated with `bun scripts/build-beta-site-menu.ts` after Beta data changes, so menu, pages and counts never drift.
