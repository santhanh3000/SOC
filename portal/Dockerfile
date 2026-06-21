# OwlSOC portal image (Next.js, LAUNCH_REVIEW). Build context: ./portal
#
# NEXT_PUBLIC_* values are inlined at BUILD time (browser-safe Supabase URL/anon key) — pass them
# as build args. API_BASE_URL is SERVER-ONLY and read at RUNTIME by the BFF (never shipped to the
# browser), so it is plain env on the running service.

FROM node:20-slim AS build
WORKDIR /portal
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG NEXT_PUBLIC_SUPABASE_URL=""
ARG NEXT_PUBLIC_SUPABASE_ANON_KEY=""
ENV NEXT_PUBLIC_SUPABASE_URL=$NEXT_PUBLIC_SUPABASE_URL \
    NEXT_PUBLIC_SUPABASE_ANON_KEY=$NEXT_PUBLIC_SUPABASE_ANON_KEY \
    NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:20-slim
WORKDIR /portal
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1
COPY --from=build /portal/package.json /portal/package-lock.json ./
RUN npm ci --omit=dev
COPY --from=build /portal/.next ./.next
COPY --from=build /portal/next.config.mjs ./
RUN useradd --create-home --shell /usr/sbin/nologin owlsoc && chown -R owlsoc:owlsoc /portal
USER owlsoc
EXPOSE 3000
CMD ["sh", "-c", "npx next start -p ${PORT:-3000}"]
