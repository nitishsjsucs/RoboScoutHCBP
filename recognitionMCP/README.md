# Recognition MCP Server

This is an HTTP-based MCP server that helps identify users from a list using Gemini AI.

## Setup

1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Environment Variables:**
    Copy `.env.example` to `.env` and add your Google API Key.
    ```bash
    cp .env.example .env
    # Edit .env and set GOOGLE_API_KEY
    ```

## Running the Server

Run the server using Python:

```bash
python main.py
```

The server will start on `http://0.0.0.0:8000`.

## MCP Endpoints

-   **SSE Endpoint:** `http://localhost:8000/sse`
-   **Messages Endpoint:** `http://localhost:8000/messages`

## Tools

### `identify_users`
-   **Description:** Finds relevant users from the directory based on a name search. Uses AI to find fuzzy matches.
-   **Input:** `name_query` (string)
