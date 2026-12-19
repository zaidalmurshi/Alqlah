~ $ echo "# Alqlah" >> README.md
d README.md
git commit -m "first commit"
git branch -M main
git remote add origin https://github.com/zaidalmurshi/Alqlah.git
git push -u origin~ $ git init
Reinitialized existing Git repository in /data/data/com.termux/files/home/.git/
~ $ git add README.md
~ $ git commit -m "first commit"
Author identity unknown

*** Please tell me who you are.

Run

  git config --global user.email "you@example.com"
  git config --global user.name "Your Name"

to set your account's default identity.
Omit --global to set the identity only in this repository.

fatal: unable to auto-detect email address (got 'u0_a568@localhost.(none)')
~ $ git branch -M main
~ $ git remote add origin https://github.com/zaidalmurshi/Alqlah.git
error: remote origin already exists.
~ $ git push -u origin main
error: src refspec main does not match any
error: failed to push some refs to 'https://github.com/zaidalmurshi/Alqlah.git'
~ $git config --global user.email "you@example.com"
git config --global user.name "zaidalmurshi"
