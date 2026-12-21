import { NextRequest, NextResponse } from "next/server";
export function middleware(req: NextRequest) {
  if (process.env.CATALOG_ONLY === "1") {
    return NextResponse.redirect(new URL("/valorant", req.url));
  }
  return NextResponse.next();
}
export const config = {
  matcher: ["/login", "/signup", "/dashboard", "/store", "/night-market", "/history", "/wishlist", "/settings", "/bundles"],
};
