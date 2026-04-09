import { NextRequest, NextResponse } from "next/server";

function backendUrl(path: string[], search: string): string {
  const base = process.env.API_BASE_URL || "http://backend:8000";
  const endpoint = `${base.replace(/\/$/, "")}/api/${path.join("/")}`;
  return `${endpoint}${search}`;
}

function authHeader(): string {
  const user = process.env.PROXY_BASIC_USER || "admin";
  const pass = process.env.PROXY_BASIC_PASS || "change_me";
  return `Basic ${Buffer.from(`${user}:${pass}`).toString("base64")}`;
}

async function proxy(req: NextRequest, path: string[]): Promise<NextResponse> {
  const target = backendUrl(path, req.nextUrl.search);
  const headers = new Headers(req.headers);
  headers.set("authorization", authHeader());
  headers.delete("host");

  const method = req.method.toUpperCase();
  const body = method === "GET" || method === "HEAD" ? undefined : await req.text();

  const upstream = await fetch(target, {
    method,
    headers,
    body,
    cache: "no-store",
  });

  const responseHeaders = new Headers(upstream.headers);
  responseHeaders.delete("content-encoding");
  responseHeaders.delete("content-length");
  responseHeaders.delete("transfer-encoding");

  return new NextResponse(upstream.body, {
    status: upstream.status,
    headers: responseHeaders,
  });
}

export async function GET(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function POST(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function PUT(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function PATCH(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function DELETE(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  return proxy(req, path);
}
