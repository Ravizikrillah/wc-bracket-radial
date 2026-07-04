#!/bin/bash
# deploy.sh - Deploy wc-bracket to Vercel production

# Set colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Starting deployment to Vercel production...${NC}"

# Check if Vercel is configured
if [ ! -d ".vercel" ]; then
    echo -e "${YELLOW}⚠️  Warning: .vercel directory not found. This project might not be linked yet.${NC}"
    echo -e "${BLUE}Running vercel link...${NC}"
    npx vercel link --yes
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ Error: Vercel link failed.${NC}"
        exit 1
    fi
fi

# Run Vercel deploy
echo -e "${BLUE}📦 Deploying project to production...${NC}"
npx vercel --prod --yes

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Deployment successful!${NC}"
else
    echo -e "${RED}❌ Error: Deployment failed.${NC}"
    exit 1
fi
