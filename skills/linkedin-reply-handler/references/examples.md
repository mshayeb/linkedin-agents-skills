# Examples — LinkedIn Reply Handler

## Example — single comment

> User: "Reply to this: https://www.linkedin.com/feed/update/urn:li:activity:7500000000000000000?commentUrn=urn%3Ali%3Acomment%3A%28activity%3A7500000000000000000%2C7500000000000000001%29"
>
> Skill: parses → post 7500000000000000000, comment 7500000000000000001. Fetches thread. Sees: post-author's post → the user's comment ("bottleneck moved to judging") → author's reply ("How do you train that judgment on your team?"). Drafts R1 Answer-Their-Question variant. Shows approval card.
>
> User: "post"
>
> Skill: react APPRECIATION on the author's reply → pause 12s → post reply with parentComment set to the user's original comment URN (the TOP level, not the author's reply).

## Example — whole thread

> User: "Reply to everyone on this post: https://www.linkedin.com/posts/<author>_activity-<id>"
>
> Skill: resolves the post URN, fetches 23 comments (7 top-level, 16 replies). Filters out 6 ("Great post!" x4, 1 duplicate, 1 spam link). Drafts 17 replies, each tagged with author, quoted comment, reply, reaction, and parentComment URN. Shows one batch approval card.
>
> User: "post all except the one to Priya, I'll handle that myself"
>
> Skill: publishes the 16 approved replies (react then reply, per comment), skips Priya's.
