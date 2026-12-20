import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "ValoStore",
    short_name: "ValoStore",
    description: "ValoStore storefront",
    start_url: "/",
    display: "standalone",
    background_color: "#0F1923",
    theme_color: "#0F1923",
    icons: [
      {
        src: "/icons/icon.svg",
        sizes: "any",
        type: "image/svg+xml",
        purpose: "any",
      },
    ],
  };
}
