---
title: API basics
description: Connect a script or agent to TastefulKit with a personal API key and read existing catalogue data.
---

# Read TastefulKit from a script or agent

API and MCP access, including available DESIGN.md guides, is free. Create an account
and use your automatically provisioned API key. No subscription is required.


The API lets you search the design library, fetch a design, and check which account a key belongs to. You can read this documentation without signing in; API requests require a personal API key.

## Get a key

Sign in and choose **Copy AI Tooling Installation Prompt** on the [How to Use guide](/how-to-use/) to copy a ready-to-use prompt containing your API key. For scripts, store the key securely as `TASTEFULKIT_API_KEY` in your local environment. **Rotate key** in [Settings](/settings) creates a replacement and invalidates all previous keys.

## Use a connected agent

For [hosted MCP](/docs/api-reference/mcp/), save the [key-free standing instructions](/how-to-use/#standing-instructions) in your private agent settings. Start with `get_design_context` and supply your project key as `project` for project work. Use `get_design_tokens` for color and type samples, then check citations with `review_design_decisions`. These are MCP calls, not REST paths.

## Send the key in a header

The API base URL is `https://tastefulkit.com/api`. Send the key using `Authorization: Bearer`, not a URL parameter.

```bash
curl 'https://tastefulkit.com/api/user' \
  -H "Authorization: Bearer $TASTEFULKIT_API_KEY"
```

This request checks your key and returns basic details for its account. See the [User API](/docs/api-reference/user/) for the response shape.

## Search and fetch designs

Follow the [Design Library API guide](/docs/api-reference/design-library/) for filters, pagination, and screenshot links. The [interactive API schema](/api/docs) lists the available request fields and endpoints.

## Resolve authentication errors

HTTP **401** means the key is missing, invalid, inactive, or not authorized for the operation. Check that your environment variable is set, send the header, and replace an old key if you rotated it. Signing into the website alone does not authenticate a script's request.

Do not put keys in browser-side JavaScript, shared screenshots, public repositories, or logs.
