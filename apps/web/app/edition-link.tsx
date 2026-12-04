import NextLink from "next/link";
import type { ComponentProps } from "react";
import { publicDemo, siteBase } from "./edition";

type Props = Omit<ComponentProps<"a">, "href"> & { href: string };

export default function EditionLink({ href, ...props }: Props) {
  if (!publicDemo) return <NextLink href={href} {...props} />;
  const separator = href.indexOf("?");
  const path = separator < 0 ? href : href.slice(0, separator);
  const query = separator < 0 ? "" : href.slice(separator);
  return <a href={siteBase + (path.endsWith("/") ? path : path + "/") + query} {...props} />;
}
