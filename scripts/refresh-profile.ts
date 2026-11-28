// Refresh public-only GitHub metrics. No dependencies or personal token required.
type Repo = {
  private: boolean;
  fork: boolean;
  archived: boolean;
  stargazers_count: number;
  owner: { login: string };
};

const owner = "vicimpa";
const repos: Repo[] = [];
for (let page = 1; ; page++) {
  const url = new URL("https://api.github.com/users/" + owner + "/repos");
  url.search = new URLSearchParams({
    type: "owner", per_page: "100", page: String(page), sort: "full_name",
  }).toString();
  const response = await fetch(url, {
    headers: {
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "vicimpa-profile",
    },
    signal: AbortSignal.timeout(30_000),
  });
  if (!response.ok) throw new Error("GitHub API: " + response.status);
  const batch: Repo[] = await response.json();
  if (!Array.isArray(batch)) throw new Error("Invalid repository response");
  repos.push(...batch.filter(r =>
    r.private === false && r.owner?.login.toLowerCase() === owner
  ));
  if (batch.length < 100) break;
}
if (repos.length === 0) throw new Error("No public repositories; refusing to overwrite metrics");

const originals = repos.filter(r => !r.fork);
const stars = originals.reduce((total, repo) => total + repo.stargazers_count, 0);
const format = (n: number) => n.toLocaleString("ru-RU");
const stats = [
  "<!-- LABS_STATS_START -->",
  '<p align="center"><b>' + format(repos.length) + '</b> публичных репозиториев &nbsp;·&nbsp; <b>' +
    format(originals.length) + '</b> собственных репозиториев (без форков) &nbsp;·&nbsp; <b>' +
    format(stars) + '</b> звёзд на них</p>',
  "<!-- LABS_STATS_END -->",
].join("\n");

const file = Bun.file("README.md");
const readme = await file.text();
const marker = /<!-- LABS_STATS_START -->[\s\S]*?<!-- LABS_STATS_END -->/g;
if ([...readme.matchAll(marker)].length !== 1) throw new Error("Expected exactly one metrics block");
const next = readme.replace(marker, () => stats);
if (next !== readme) await Bun.write("README.md", next);
console.log("Public metrics:", { repositories: repos.length, originals: originals.length, stars });
