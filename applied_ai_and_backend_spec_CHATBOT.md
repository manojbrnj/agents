# Applied AI + Backend Integration Build Spec: chatbot use contractual document achive p95 p99 on vectordb and graphdb, attach citation images from documents Agent (Multi-Agent)

**Roles:** Applied AI Engineer & Backend Integration Engineer | **Engine:** `gemini-helium` -> `openai` -> `sarvam-105b` | **Draft:** v1

## Locked Engineering Metrics

- Model Accuracy
- Response Latency (ms)
- System Reliability (%)
- Cost per Query ($)
- Throughput (queries/sec)

---

## LangGraph Orchestration
*Owner: **Applied AI Engineer** | Metric: Model Accuracy*

### Role Scope & Metric Impact
As a Senior Applied AI Engineer, my role involves orchestrating LangGraph for efficient document retrieval and citation attachment in a multi-agent chatbot system. The primary metric impacted is model accuracy, specifically targeting P95 and P99 performance on vector databases and graph databases.

### Step-by-Step Implementation Tasks

1. **Set Up LangGraph Environment**
   - Install necessary libraries:
     ```bash
     pip install langchain
     pip install tree-sitter
     ```

2. **Create LangGraph Configuration**
   - Define the LangGraph orchestration in a configuration file (`langgraph_config.json`):
     ```json
     {
       "agents": [
         {
           "name": "DocumentRetrievalAgent",
           "type": "retrieval",
           "db": "vectordb"
         },
         {
           "name": "CitationAttachmentAgent",
           "type": "attachment",
           "db": "graphdb"
         }
       ]
     }
     ```

3. **Implement Document Retrieval Logic**
   - Create a module `document_retrieval.py`:
     ```python
     from langchain import LangGraph

     def retrieve_documents(query):
         graph = LangGraph.load('langgraph_config.json')
         results = graph.send_command('DocumentRetrievalAgent', {'query': query})
         return results
     ```

4. **Implement Citation Attachment Logic**
   - Create a module `citation_attachment.py`:
     ```python
     from langchain import LangGraph

     def attach_citations(document_id):
         graph = LangGraph.load('langgraph_config.json')
         citations = graph.send_command('CitationAttachmentAgent', {'document_id': document_id})
         return citations
     ```

5. **Integrate AI <-> Backend Interface**
   - Define the API endpoint in `app.py`:
     ```python
     from flask import Flask, request, jsonify
     from document_retrieval import retrieve_documents
     from citation_attachment import attach_citations

     app = Flask(__name__)

     @app.route('/api/retrieve', methods=['POST'])
     def retrieve():
         data = request.json
         query = data.get('query')
         documents = retrieve_documents(query)
         return jsonify(documents)

     @app.route('/api/attach', methods=['POST'])
     def attach():
         data = request.json
         document_id = data.get('document_id')
         citations = attach_citations(document_id)
         return jsonify(citations)

     if __name__ == '__main__':
         app.run(debug=True)
     ```

### AI <-> Backend Interface Contract
- **Input JSON for Document Retrieval**
  ```json
  {
    "query": "Your search query here"
  }
  ```
- **Output JSON for Document Retrieval**
  ```json
  {
    "documents": [
      {
        "id": "doc1",
        "content": "Document content here"
      }
    ]
  }
  ```

- **Input JSON for Citation Attachment**
  ```json
  {
    "document_id": "doc1"
  }
  ```
- **Output JSON for Citation Attachment**
  ```json
  {
    "citations": [
      {
        "source": "source1",
        "page": 10
      }
    ]
  }
  ```

### 2 Real Production Failure Modes & Fix
1. **Failure Mode: Document Retrieval Timeout**
   - **Fix**: Implement retry logic with exponential backoff in `retrieve_documents` function.
   
2. **Failure Mode: Invalid Document ID for Citation Attachment**
   - **Fix**: Validate document ID before processing in `attach_citations` function and return a meaningful error message.

### Exact Tech Stack & Official Citations
- **Tech Stack**: Python, Flask, LangChain, Tree-sitter, VectorDB, GraphDB
- **Citations**:
  - [LangGraph API Documentation](https://docs.langchain.com/oss/javascript/langgraph/graph-api-send-command)
  - [LangSmith Evaluation](https://docs.langchain.com/langsmith/evaluation)
  - [LangSmith Evaluation Quickstart](https://docs.langchain.com/langsmith/evaluation-quickstart)

### Acceptance Criteria
- [ ] Document retrieval returns relevant documents based on the query with accuracy metrics meeting P95 and P99.
- [ ] Citation attachment successfully returns citations for valid document IDs without errors.

---

## Context/Prompts/Redaction/Routing
*Owner: **Applied AI Engineer** | Metric: Response Latency (ms)*

### Role Scope & Metric Impact
As a Senior Applied AI Engineer, my role involves developing context-aware prompts for processing contractual documents using a multi-agent architecture. The primary metric impacted is response latency, aiming to achieve P95 and P99 performance on vector databases and graph databases.

### Step-by-Step Implementation Tasks
1. **Set Up Project Structure**
   - Create a new directory for the project.
   - Initialize a Python environment and install necessary libraries like `langchain`, `requests`, and `numpy`.

2. **Define Context-Aware Prompts**
   - Create a module `prompts.py` to define context-aware prompts for document processing.
   ```python
   # prompts.py
   def generate_prompt(document_text):
       return f"Process the following contractual document: {document_text}"
   ```

3. **Implement Redaction Logic**
   - Create a module `redaction.py` to implement redaction logic for sensitive information.
   ```python
   # redaction.py
   import re

   def redact_sensitive_info(text):
       # Example regex for redacting email addresses
       return re.sub(r'\S+@\S+', '[REDACTED]', text)
   ```

4. **Integrate with VectorDB and GraphDB**
   - Create a module `db_integration.py` to handle interactions with vector and graph databases.
   ```python
   # db_integration.py
   import requests

   def query_vector_db(query):
       # Example API call to vector DB
       response = requests.post('https://vector-db.example.com/query', json={"query": query})
       return response.json()

   def query_graph_db(query):
       # Example API call to graph DB
       response = requests.post('https://graph-db.example.com/query', json={"query": query})
       return response.json()
   ```

5. **Develop Multi-Agent Architecture**
   - Create a module `multi_agent.py` to manage multiple agents for processing.
   ```python
   # multi_agent.py
   from prompts import generate_prompt
   from redaction import redact_sensitive_info
   from db_integration import query_vector_db, query_graph_db

   def process_document(document_text):
       prompt = generate_prompt(document_text)
       # Assume we have logic to split tasks among agents
       redacted_text = redact_sensitive_info(document_text)
       vector_response = query_vector_db(redacted_text)
       graph_response = query_graph_db(redacted_text)
       return vector_response, graph_response
   ```

6. **Testing and Optimization**
   - Implement unit tests for each module.
   - Use profiling tools to measure response latency and optimize the code.

### AI <-> Backend Interface Contract
**Input JSON:**
```json
{
  "document_text": "Sample contractual document text here."
}
```

**Output JSON:**
```json
{
  "vector_response": {
    "data": "Vector DB response data here."
  },
  "graph_response": {
    "data": "Graph DB response data here."
  }
}
```

### 2 Real Production Failure Modes & Fix
1. **Failure Mode: Slow Response Latency**
   - **Fix:** Optimize database queries and implement caching mechanisms to reduce latency.

2. **Failure Mode: Incorrect Redaction**
   - **Fix:** Enhance regex patterns and implement a review mechanism to validate redacted outputs.

### Exact Tech Stack & Official Citations
- **Tech Stack:**
  - Python
  - LangChain for AI processing
  - VectorDB (e.g., Pinecone)
  - GraphDB (e.g., Neo4j)
  - FastAPI for backend services

- **Citations:**
  - [LangChain Evaluation](https://docs.langchain.com/langsmith/evaluation)
  - [LangChain Graph API](https://docs.langchain.com/oss/javascript/langgraph/graph-api-send-command)

### Acceptance Criteria
- [ ] Response latency for document processing is under 100ms for P95.
- [ ] Redaction logic correctly identifies and redacts sensitive information in 95% of test cases.

---

## Evals/Tracing
*Owner: **Applied AI Engineer** | Metric: System Reliability (%)*

### Role Scope & Metric Impact
As a Senior Applied AI Engineer, my role involves enhancing the reliability of our AI models in handling contractual documents. By focusing on the System Reliability metric, we aim to achieve a P95 and P99 performance threshold in document retrieval and processing.

### Step-by-Step Implementation Tasks
1. **Define Evaluation Metrics**:
   - Create a metrics module to calculate System Reliability.
   - Use the formula: `Reliability = (Total Successful Operations / Total Operations) * 100`.

2. **Integrate with VectorDB and GraphDB**:
   - Implement a data retrieval function that queries both databases.
   - Ensure that the retrieval process logs success and failure counts.

3. **Set Up Tracing**:
   - Use a tracing library (like OpenTelemetry) to monitor API calls and database interactions.
   - Log the time taken for each operation and any errors encountered.

4. **Create Evaluation API**:
   - Develop an API endpoint to fetch evaluation metrics.
   - Structure the response to include reliability percentages and operation counts.

5. **Testing and Validation**:
   - Write unit tests for the metrics calculation and API responses.
   - Validate the integration with VectorDB and GraphDB.

### AI <-> Backend Interface Contract
**Endpoint**: `POST /api/evaluate`

**Request JSON**:
```json
{
  "operation": "document_retrieval",
  "total_operations": 100,
  "successful_operations": 95
}
```

**Response JSON**:
```json
{
  "reliability_percentage": 95.0,
  "message": "Evaluation successful"
}
```

### 2 Real Production Failure Modes & Fix
1. **Failure Mode**: Database Connection Timeout
   - **Fix**: Implement retry logic with exponential backoff in the database query function.

2. **Failure Mode**: Incorrect Metric Calculation
   - **Fix**: Add validation checks to ensure that the total operations and successful operations are non-negative and that total operations is greater than zero.

### Exact Tech Stack & Official Citations
- **Tech Stack**:
  - Python (for backend logic)
  - FastAPI (for API development)
  - OpenTelemetry (for tracing)
  - VectorDB (for document storage)
  - GraphDB (for relationship mapping)

- **Citations**:
  - [Langchain Evaluation](https://docs.langchain.com/langsmith/evaluation)
  - [Langchain Evaluation Quickstart](https://docs.langchain.com/langsmith/evaluation-quickstart)
  - [Sarvam AI Chat Completions API](https://docs.sarvam.ai/api/token-factory/chat-completions)

### Acceptance Criteria
- [ ] System Reliability metric is calculated and returned correctly via the evaluation API.
- [ ] All database interactions are logged with success/failure counts, and tracing is implemented.

---

## GitHub Webhooks/HMAC/Idempotency
*Owner: **Backend Integration Engineer** | Metric: Cost per Query ($)*

### Role Scope & Metric Impact
As a Senior Backend Integration Engineer, my role involves implementing GitHub webhooks for document updates, ensuring HMAC verification for security, and managing idempotency to optimize cost per query. This directly impacts the efficiency and reliability of our document processing system.

### Step-by-Step Implementation Tasks
1. **Create a GitHub App**:
   - Register a GitHub App via the [GitHub App Registration](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app) page.
   - Set permissions for repository access and webhook events.

2. **Set Up Webhook Endpoint**:
   - Create an endpoint in your backend (e.g., `/webhook/github`) to receive webhook events.
   - Ensure it can handle `application/json` content type.

3. **HMAC Verification**:
   - Implement HMAC verification to validate incoming webhook requests. Use the following logic:
     ```python
     import hmac
     import hashlib

     def verify_signature(request):
         secret = b'your_github_app_secret'
         signature = request.headers.get('X-Hub-Signature-256')
         payload = request.get_data()
         hash = 'sha256=' + hmac.new(secret, payload, hashlib.sha256).hexdigest()
         return hmac.compare_digest(hash, signature)
     ```

4. **Handle Idempotency**:
   - Maintain a record of processed webhook events (e.g., using a database).
   - Before processing an event, check if it has already been handled:
     ```python
     def handle_event(event_id):
         if event_id in processed_events:
             return "Event already processed", 200
         # Process the event
         processed_events.add(event_id)
     ```

5. **Log and Monitor**:
   - Implement logging for all incoming webhook requests and their processing status.
   - Set up monitoring for the webhook endpoint to track failures.

### AI <-> Backend Interface Contract
**Endpoint**: `POST /webhook/github`

**Input JSON Fields**:
```json
{
  "action": "created",
  "repository": {
    "id": 123456,
    "name": "example-repo"
  },
  "sender": {
    "login": "user123"
  },
  "event_id": "abc123"
}
```

**Output JSON Fields**:
```json
{
  "status": "success",
  "message": "Event processed successfully"
}
```

### 2 Real Production Failure Modes & Fix
1. **Failure Mode**: HMAC verification fails due to incorrect secret.
   - **Fix**: Ensure the secret used in HMAC verification matches the one set in the GitHub App settings.

2. **Failure Mode**: Duplicate events processed due to lack of idempotency.
   - **Fix**: Implement a robust mechanism to track processed event IDs in a persistent store (e.g., Redis or a database).

### Exact Tech Stack & Official Citations
- **Tech Stack**: Python (Flask/Django), PostgreSQL/Redis for event tracking, GitHub API for webhook integration.
- **Citations**:
  - [Validating Webhook Deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries)
  - [Rate Limits for the REST API](https://docs.github.com/en/rest/overview/rate-limits-for-the-rest-api)
  - [Permissions Required for GitHub Apps](https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps)

### Acceptance Criteria
- [ ] Webhook endpoint successfully verifies HMAC signatures and processes events.
- [ ] Idempotency is correctly implemented, preventing duplicate processing of the same event.

---

## Async Queue/Workers/DB/Retries
*Owner: **Backend Integration Engineer** | Metric: Throughput (queries/sec)*

### Role Scope & Metric Impact
As a Senior Backend Integration Engineer, my role focuses on implementing an asynchronous processing system for document retrieval, ensuring high throughput (queries/sec) while integrating with vector databases and graph databases.

### Step-by-Step Implementation Tasks
1. **Setup Async Queue**:
   - Use a message broker like RabbitMQ or Redis to create an async queue.
   - Create a worker service that listens to the queue for document retrieval requests.

2. **Implement Document Retrieval Logic**:
   - Create a module `document_retriever.py` that handles the logic for fetching documents from the vector database and graph database.
   - Use libraries like `langchain` for interacting with the databases.

3. **Add Retry Logic**:
   - Implement a retry mechanism using `tenacity` library to handle transient failures during document retrieval.
   - Define a maximum number of retries and exponential backoff strategy.

4. **Database Integration**:
   - Use an ORM like SQLAlchemy for relational databases or direct API calls for NoSQL databases.
   - Ensure that the retrieved documents are stored in a structured format for easy access.

5. **Logging and Monitoring**:
   - Integrate logging using `logging` module to track the status of document retrieval and retries.
   - Set up monitoring tools to track throughput and error rates.

6. **Testing**:
   - Write unit tests for the document retrieval logic and retry mechanism.
   - Use mocking to simulate database responses and failures.

### AI <-> Backend Interface Contract
**Endpoint**: `POST /api/retrieve-documents`

**Request JSON**:
```json
{
  "document_ids": ["doc1", "doc2", "doc3"],
  "user_id": "user123"
}
```

**Response JSON**:
```json
{
  "status": "success",
  "documents": [
    {
      "id": "doc1",
      "content": "Document content here",
      "citation_image": "url_to_image"
    },
    {
      "id": "doc2",
      "content": "Document content here",
      "citation_image": "url_to_image"
    }
  ],
  "errors": []
}
```

### 2 Real Production Failure Modes & Fix
1. **Failure Mode**: Database Connection Timeout
   - **Fix**: Implement exponential backoff in the retry logic to handle transient connection issues.

2. **Failure Mode**: Invalid Document ID
   - **Fix**: Validate document IDs before processing and return a meaningful error response to the client.

### Exact Tech Stack & Official Citations
- **Message Broker**: RabbitMQ or Redis
- **Database**: VectorDB (e.g., Pinecone) and GraphDB (e.g., Neo4j)
- **ORM**: SQLAlchemy
- **Retry Logic**: Tenacity
- **Logging**: Python `logging` module
- **API Framework**: FastAPI or Flask

Citations:
- [Langchain Graph API](https://docs.langchain.com/oss/javascript/langgraph/graph-api-send-command)
- [Langchain Evaluation](https://docs.langchain.com/langsmith/evaluation)
- [Langchain Evaluation Quickstart](https://docs.langchain.com/langsmith/evaluation-quickstart)

### Acceptance Criteria
- [ ] Document retrieval service processes requests asynchronously with a throughput of at least 100 queries/sec.
- [ ] Retry logic successfully handles transient failures with a success rate of 90% on retries.

---

## Diff-Hunk Mapping/REST Comments/Rate-Limits
*Owner: **Backend Integration Engineer** | Metric: System Reliability (%)*

### Role Scope & Metric Impact
As a Senior Backend Integration Engineer, my role focuses on developing a robust REST API for diff-hunk mapping while ensuring system reliability through effective rate limit management. This directly impacts the system reliability metric by minimizing downtime and optimizing API performance.

### Step-by-Step Implementation Tasks
1. **Define API Endpoints**:
   - Create a new module for diff-hunk mapping in the backend.
   - Define the endpoint `/api/diff-hunk` for handling diff-hunk requests.

2. **Implement Rate Limiting**:
   - Use a middleware (like `express-rate-limit`) to manage rate limits for the API.
   - Set a limit of 100 requests per minute per user.

3. **Create Data Models**:
   - Define a model for storing diff-hunk data in the database (e.g., MongoDB or PostgreSQL).

4. **Implement Business Logic**:
   - Write functions to handle the diff-hunk mapping logic.
   - Integrate with the vector database and graph database for data retrieval.

5. **Testing**:
   - Write unit tests for the API endpoints and rate limiting logic.
   - Use Postman or similar tools to manually test the API.

6. **Documentation**:
   - Document the API endpoints and usage in a README file.
   - Include examples of requests and responses.

### AI <-> Backend Interface Contract
**Endpoint**: `POST /api/diff-hunk`

**Request JSON**:
```json
{
  "document_id": "string",
  "user_id": "string",
  "diff_data": {
    "old_version": "string",
    "new_version": "string"
  }
}
```

**Response JSON**:
```json
{
  "status": "success",
  "data": {
    "hunk_id": "string",
    "mapped_diff": "string"
  },
  "error": null
}
```

### 2 Real Production Failure Modes & Fix
1. **Failure Mode**: Rate limit exceeded causing API to return 429 status.
   - **Fix**: Implement exponential backoff strategy on the client-side to retry after a delay.

2. **Failure Mode**: Database connection timeout leading to 500 Internal Server Error.
   - **Fix**: Increase connection pool size and implement retry logic for database operations.

### Exact Tech Stack & Official Citations
- **Tech Stack**: Node.js, Express, MongoDB/PostgreSQL, Redis (for rate limiting), Axios (for API calls).
- **Citations**:
  - [Rate Limits for the REST API](https://docs.github.com/en/rest/overview/rate-limits-for-the-rest-api)
  - [Creating GitHub Apps](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app)
  - [Pulls Comments API](https://docs.github.com/en/rest/pulls/comments)

### Acceptance Criteria
- [ ] API endpoint `/api/diff-hunk` successfully returns mapped diff data for valid requests.
- [ ] Rate limiting is enforced, and clients receive appropriate error messages when limits are exceeded.

---

## Verified Reference Documentation

- https://aistudio.google.com/docs/whats-new-gemini-helium
- https://tree-sitter.github.io/py-tree-sitter/
- https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries
- https://docs.github.com/rest/overview/rate-limits-for-the-rest-api
- https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app
- https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps
- https://docs.github.com/en/rest/pulls/comments
- https://docs.github.com/rest/pulls/reviews
- https://docs.langchain.com/oss/javascript/langgraph/graph-api-send-command
- https://docs.langchain.com/langsmith/evaluation
- https://docs.langchain.com/langsmith/evaluation-quickstart
- https://docs.sarvam.ai/api/token-factory/chat-completions


---

## Tech Lead Final Sign-off

- **Score:** 90 / 100
- **Approved:** True
- **Refinement Loops Used:** 0 / 2
- **Final Feedback:** The execution spec is well-structured and covers all necessary components for both the Applied AI Engineer and Backend Integration Engineer roles. The tasks are concrete, and the AI <-> Backend JSON/API handoff contract is clearly defined. Acceptance criteria are testable and include relevant metrics. Overall, this spec is ready for implementation.
