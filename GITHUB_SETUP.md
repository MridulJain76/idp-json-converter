# GitHub Setup Guide

Follow these steps to push your project to GitHub:

## Step 1: Initialize Git Repository

Open terminal/command prompt in your project folder and run:

```bash
cd "c:\Users\mridu\OneDrive\Desktop\Extraction Software"
git init
```

## Step 2: Add Files to Git

```bash
git add .
```

## Step 3: Create Initial Commit

```bash
git commit -m "Initial commit: IDP JSON to Excel Converter"
```

## Step 4: Create GitHub Repository

1. Go to https://github.com
2. Click the "+" icon in top right
3. Select "New repository"
4. Enter repository name: `idp-json-converter` (or your preferred name)
5. Add description: "Production-ready Streamlit app for converting IDP JSON to Excel"
6. Choose Public or Private
7. **DO NOT** initialize with README (we already have one)
8. Click "Create repository"

## Step 5: Connect Local Repository to GitHub

Copy the commands from GitHub (they'll look like this):

```bash
git remote add origin https://github.com/YOUR_USERNAME/idp-json-converter.git
git branch -M main
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual GitHub username.

## Step 6: Verify Upload

1. Refresh your GitHub repository page
2. You should see all your files uploaded

## Optional: Update README

Before pushing, update the README.md file:
- Replace `yourusername` with your actual GitHub username
- Add your name in the Author section
- Update any other placeholder text

Then commit and push the changes:

```bash
git add README.md
git commit -m "Update README with correct username"
git push
```

## Future Updates

When you make changes to your code:

```bash
git add .
git commit -m "Description of changes"
git push
```

## Common Git Commands

- `git status` - Check what files have changed
- `git log` - View commit history
- `git pull` - Get latest changes from GitHub
- `git clone <url>` - Clone repository to another location

## Troubleshooting

### If you get authentication errors:
1. Use GitHub Personal Access Token instead of password
2. Go to GitHub Settings → Developer settings → Personal access tokens
3. Generate new token with "repo" permissions
4. Use token as password when prompted

### If you need to change remote URL:
```bash
git remote set-url origin https://github.com/YOUR_USERNAME/idp-json-converter.git
```

---

That's it! Your project is now on GitHub! 🎉
