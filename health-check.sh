#!/usr/bin/env bash
# ===========================================
# 🩺 DockChat Health Check Script
# ===========================================
# Checks container health and app availability
# Author: Gaurav Chile
# ===========================================

RED="\033[0;31m"
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
CYAN="\033[0;36m"
BOLD="\033[1m"
RESET="\033[0m"

echo -e "${BOLD}${CYAN}\n🚀 Checking DockChat stack health...\n${RESET}"

# Containers to check
containers=(dockchat-redis dockchat-web dockchat-nginx)

# Function to print status
check_container() {
  local name=$1
  local status
  status=$(docker inspect --format='{{.State.Health.Status}}' "$name" 2>/dev/null)

  if [ "$status" == "healthy" ]; then
    echo -e "✅ ${GREEN}${name}${RESET} — Healthy"
  elif [ "$status" == "unhealthy" ]; then
    echo -e "❌ ${RED}${name}${RESET} — Unhealthy"
  elif [ -z "$status" ]; then
    echo -e "⚠️  ${YELLOW}${name}${RESET} — No healthcheck or container not running"
  else
    echo -e "⏳ ${CYAN}${name}${RESET} — $status"
  fi
}

# Run checks
for c in "${containers[@]}"; do
  check_container "$c"
done

echo -e "\n${BOLD}${CYAN}🌐 Verifying web accessibility...${RESET}"
if curl -fsS http://localhost:8080/healthz >/dev/null 2>&1; then
  echo -e "✅ ${GREEN}Flask API reachable at http://localhost:8080/healthz${RESET}"
else
  echo -e "❌ ${RED}Flask API unreachable on port 8080${RESET}"
fi

echo -e "\n${BOLD}${CYAN}🔍 Top 3 recent web logs:${RESET}"
docker logs --tail 3 dockchat-web 2>/dev/null || echo -e "${YELLOW}⚠️  No logs found${RESET}"

echo -e "\n${BOLD}${CYAN}📊 Docker Resource Usage:${RESET}"
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep "dockchat" || echo -e "${YELLOW}⚠️  No active DockChat containers${RESET}"

echo -e "\n${BOLD}${GREEN}✅ DockChat health check complete!${RESET}\n"

