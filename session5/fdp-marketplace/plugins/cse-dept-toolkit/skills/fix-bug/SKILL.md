---
name: fix-bug
description: Fix a bug the disciplined way - reproduce, root cause, fix, prove. Use when the user reports a bug and asks for a fix.
argument-hint: <what is going wrong>
---
Bug report: $ARGUMENTS

Work through these four steps in order. Report each one under its own heading.

1. Reproduce. Show the exact steps, or a check that fails, demonstrating the bug. Do not change any code in this step.
2. Root cause. Explain in two or three sentences why it happens. Name the file and the lines.
3. Fix. Make the smallest change that removes the root cause.
4. Prove. Repeat step 1 and show that it now passes. Check that the features next to it still work.

If you cannot reproduce the bug, stop after step 1 and tell the user what you tried.
