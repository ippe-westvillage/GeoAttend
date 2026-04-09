import { NextRequest, NextResponse } from "next/server";

function unauthorized() {
  return new NextResponse("Authentication required", {
    status: 401,
    headers: {
      "WWW-Authenticate": 'Basic realm="ClassAttendTrack"',
    },
  });
}

export function middleware(request: NextRequest) {
  const auth = request.headers.get("authorization");
  const user = process.env.FRONTEND_BASIC_USER || "admin";
  const pass = process.env.FRONTEND_BASIC_PASS || "change_me";

  if (!auth || !auth.startsWith("Basic ")) {
    return unauthorized();
  }

  const encoded = auth.slice(6);
  const decoded = Buffer.from(encoded, "base64").toString("utf-8");
  const [inputUser, inputPass] = decoded.split(":");

  if (inputUser !== user || inputPass !== pass) {
    return unauthorized();
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
