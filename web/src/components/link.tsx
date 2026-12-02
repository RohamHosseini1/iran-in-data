import NextLink from "next/link";
import type { ComponentProps } from "react";

/**
 * The static export drops per-route RSC prefetch files so the deploy stays
 * under Cloudflare's 20,000-file cap. Clicks still load the full-route
 * `.txt` payload. Prefetch would 404 on the files that are not uploaded.
 */
export default function Link(props: ComponentProps<typeof NextLink>) {
  return <NextLink {...props} prefetch={false} />;
}
