// Which Vite mode a branch builds with. Pure, so scripts/mode.test.mjs
// covers it without running a build.
//
// `preprod` builds with .env.preprod and `prod` with .env.production;
// everything else, including a local machine with no branch variable at
// all, builds with .env.staging. The match is exact: `preprod-fix` is a
// feature branch and builds as staging. The default is staging on purpose:
// a build that cannot tell where it is must not point at prod, nor at
// preprod.

export function modeFor(branch) {
  if (branch === "prod") return "production";
  if (branch === "preprod") return "preprod";
  return "staging";
}
