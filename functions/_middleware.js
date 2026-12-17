/**
 * Cloudflare Pages Middleware
 * 1. Permanently redirects (301) septic-compliance.pages.dev -> https://septic-compliance.webmaster-kazu.com
 *    preserving full path and query string.
 * 2. Adds X-Robots-Tag: noindex, nofollow on preview deployments (*.septic-compliance.pages.dev)
 *    to prevent duplicate content indexing while keeping preview URLs testable.
 */
const CANONICAL_HOST = "septic-compliance.webmaster-kazu.com";
const PAGES_PROD_HOST = "septic-compliance.pages.dev";

export async function onRequest(context) {
  const url = new URL(context.request.url);
  const host = url.hostname.toLowerCase();

  // 301 redirect production pages.dev host (and www. variant if ever hit) to custom domain
  if (host === PAGES_PROD_HOST || host === `www.${CANONICAL_HOST}`) {
    const target = `https://${CANONICAL_HOST}${url.pathname}${url.search}`;
    return Response.redirect(target, 301);
  }

  const response = await context.next();

  // Prevent preview subdomains (*.septic-compliance.pages.dev) from being indexed by search engines
  if (host.endsWith(`.${PAGES_PROD_HOST}`)) {
    const newResponse = new Response(response.body, response);
    newResponse.headers.set("X-Robots-Tag", "noindex, nofollow");
    return newResponse;
  }

  return response;
}
