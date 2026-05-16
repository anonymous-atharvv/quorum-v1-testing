import { type NextRequest, NextResponse } from "next/server";
import { auth0 } from "@/lib/auth0";

export async function middleware(request: NextRequest) {
  // Allow local dev login to bypass Auth0 middleware if token exists in cookies
  // or if we are on the login page itself to prevent loops.
  const { pathname } = request.nextUrl;
  
  if (pathname === "/login" || pathname.startsWith("/api/v1/auth")) {
    return NextResponse.next();
  }

  // Check for dev token in cookies (set by handleDevLogin)
  const devToken = request.cookies.get("auth_token");
  if (devToken) {
    return NextResponse.next();
  }

  return await auth0.middleware(request);
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|sitemap.xml|robots.txt|live/).*)",
  ],
};

