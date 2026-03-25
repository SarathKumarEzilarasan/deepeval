# Agent Testing

The agent testing system allows you to evaluate AI agents against predefined test cases to ensure they provide accurate and relevant responses. The system uses DeepEval for metrics evaluation and generates comprehensive reports with statistics.

For more information: https://deepeval.com/docs/metrics-llm-evals

Canonical implementation reference: [`ai_agents/testing/context.md`](../ai_agents/testing/context.md)

## Testing Modes

There are two agent testing modes:

### 1. **Eval Mode** (Regression Testing)
- **Purpose**: Check for regressions and ensure agents maintain quality standards
- **Focus**: Pass/fail results based on acceptance criteria and thresholds
- **Use Case**: Continuous integration, quality gates, regression detection
- **Output**: Pass/fail statistics, success rates, detailed failure reasons

### 2. **Benchmark Mode** (Performance Comparison)
- **Purpose**: Compare model performance and track improvements over time
- **Focus**: Deviation metrics to measure how close responses are to expected outputs
- **Use Case**: Model evaluation, A/B testing, performance tracking
- **Output**: Deviation statistics (avg, min, max), performance trends

## Directory Structure

Test data sets are organized by mode and stored as CSV files:

```
tests/data_sets/
├── eval/                           # Evaluation test cases
│   ├── knowledge_base_agent.csv
│   ├── code_generation_agent.csv
│   ├── data_lookup_agent.csv
│   └── chargebee_copilot_agent.csv
└── benchmark/                      # Benchmark test cases
    ├── knowledge_base_agent.csv
    └── [other_agents].csv
```

### Results Directory

Generated test results are stored in the `agent_results/` folder:

```
agent_results/
├── knowledge_base_agent_eval_results_crimson_rose.csv
├── knowledge_base_agent_eval_report_crimson_rose.html
├── knowledge_base_agent_benchmark_results_azure_sky.csv
└── knowledge_base_agent_benchmark_report_azure_sky.html
```

**Note**: The `agent_results/` folder is automatically created and ignored by Docker.


## Test Case Format (CSV)

Test cases are now defined in CSV format, with one row per test case.

### Standard Columns

#### Required Columns:
- **id**: Unique identifier for the test case
- **user_query** (or **user_input**): The question/prompt to send to the agent
- **expected_output** (or **expected_answer**): The expected response from the agent
- **acceptance_criteria**: Evaluation instructions describing how the output should be evaluated

#### Optional Standard Columns:
- **threshold**: Score threshold for passing (0-1). For eval mode, defaults to 0.5 if not specified. For benchmark mode, always uses 1.0
- **additional_system_instructions**: Additional system message to pass to the agent
- **context.{field_name}**: Context fields (e.g., `context.site_name`, `context.user_id`) - automatically grouped into context object

### Custom Columns

You can add any number of custom columns to slice and dice results. These columns will be:
- Automatically mapped as `cf_1`, `cf_2`, `cf_3`, etc.
- Included in the results CSV and HTML reports
- Used to generate breakdown statistics by category

**Examples of custom columns:**
- `category`: API, Billing, Subscriptions
- `complexity`: Simple, Medium, Complex
- `feature`: Invoices, Customers, Plans
- `version`: v1, v2, v3

### Example CSV Structure

```csv
id,user_query,expected_output,acceptance_criteria,threshold,category,complexity
create_customer_api,How do I create a customer using the API?,"To create a customer, send a POST request to /api/v2/customers with customer details.",The agent should provide the correct API endpoint and HTTP method.,0.7,API,Simple
list_subscriptions,Show me all active subscriptions,"To list subscriptions, use GET /api/v2/subscriptions with status=active filter.",The agent should mention the correct endpoint and filter parameter.,0.6,API,Medium
```

### Example with Context Fields

```csv
id,user_query,expected_output,acceptance_criteria,context.site_name,context.user_role
check_invoice,What's my latest invoice?,Your latest invoice is INV-001 for $99.99.,The agent should retrieve and display invoice information.,acme-corp,admin
```

### Example with Additional System Instructions

```csv
id,user_query,expected_output,acceptance_criteria,additional_system_instructions
api_explorer_query,How do I create a plan?,Send POST to /api/v2/plans with plan details.,The agent should provide API-specific guidance.,# API Explorer Context: This request is coming from the API Explorer interface.
```

Please refer existing csv files for reference.

## Running Tests

### Using the Agent Testing CLI

The CLI provides two modes for testing agents: **eval** and **benchmark**.

#### Eval Mode (Regression Testing)

```bash
# Run evaluation tests for an agent
poetry run python -m ai_agents.testing eval --agent "knowledge_base_agent" --llm-model "gpt-4.1"

# With default host (http://local.in:9000)
poetry run python -m ai_agents.testing eval --agent "code_generation_agent"

# With verbose output
poetry run python -m ai_agents.testing eval --agent "data_lookup_agent" --verbose

# To point to remote or local running server
export HOST="http://local.in:9000"
poetry run python -m ai_agents.testing eval --agent "knowledge_base_agent"  --host "$HOST"
```

#### Benchmark Mode (Performance Comparison)

```bash
# Run benchmark tests for an agent
poetry run python -m ai_agents.testing benchmark --agent "knowledge_base_agent" --llm-model "gpt-4.1"

# With default host
poetry run python -m ai_agents.testing benchmark --agent "code_generation_agent"

# With verbose output
poetry run python -m ai_agents.testing benchmark --agent "data_lookup_agent" --verbose
```

#### CLI Options

Both `eval` and `benchmark` commands support the following options:

- `--agent`: Name of the agent to test (required)
- `--host`: Base URL for the API (default: http://local.in:9000)
- `--verbose`: Enable verbose output for debugging
- `--llm-model`: LLM model ID for agent execution (e.g., gpt-4.1, gpt-4o). If not specified, the agent uses its default model
- `--no-banner`: Suppress the banner output

#### Test Output

##### Console Output

The CLI provides clear output showing:
- Test execution progress
- Pass/fail status (eval mode) or deviation scores (benchmark mode)
- Error messages (in verbose mode)
- Summary statistics

**Eval Mode Output:**
```
🧪 Agent Eval Testing - Agent: knowledge_base_agent
📍 Host: http://localhost:9000
⏰ Started: 2024-01-15 10:30:00

✅ create_customer_api: PASSED
❌ list_subscriptions: FAILED
   Reason: Response missing required filter parameter

📊 Test Summary
Total Tests: 8
  ✅ Passed: 7
  ❌ Failed: 1
  ⚠️  Errors: 0

📈 Pass Rate: 87.5%
📊 Results CSV saved to: agent_results/knowledge_base_agent_eval_results_crimson_rose.csv
📊 HTML Report saved to: agent_results/knowledge_base_agent_eval_report_crimson_rose.html
```

**Benchmark Mode Output:**
```
🧪 Agent Benchmark Testing - Agent: knowledge_base_agent
📍 Host: http://localhost:9000
⏰ Started: 2024-01-15 10:30:00

📊 Test Summary
Total Tests: 124
Average Deviation: +2.3%
Min Deviation: -5.1%
Max Deviation: +8.7%

📊 Results CSV saved to: agent_results/knowledge_base_agent_benchmark_results_azure_sky.csv
📊 HTML Report saved to: agent_results/knowledge_base_agent_benchmark_report_azure_sky.html
```

##### Generated Files

Both modes generate two files in the `agent_results/` directory:

1. **CSV Results File**: Contains all test results with input fields and output metrics
   - Eval: Includes `status`, `reason`, `metric_scores`, `execution_time`, `agent_session_url`
   - Benchmark: Includes `deviation`, `metric_scores`, `execution_time`, `agent_session_url`

2. **HTML Report**: Interactive report with:
   - Overall statistics (pass rate for eval, deviation stats for benchmark)
   - Time taken statistics (avg, min, max, p50, p75, p90, p99)
   - Breakdown by custom fields (slice and dice analysis)
   - Detailed results table with all columns
   - Expandable rows for full content viewing
   - Resizable columns for better readability
   - Clickable agent session links

## HTML Report Features

The generated HTML reports provide comprehensive analysis and visualization:

### Eval Report Features:
- **Overall Statistics**: Total tests, passed, failed, errors, pass rate
- **Time Statistics**: Average, min, max, and percentiles (p50, p75, p90, p99)
- **Breakdown by Custom Fields**: Success/failure rates grouped by each custom column
- **Detailed Results Table**: 
  - All input and output columns
  - Pass/fail status with color-coded badges (green/red)
  - Expandable rows to view full content
  - Resizable columns
  - Clickable agent session links
  - Threshold and metric scores

### Benchmark Report Features:
- **Overall Statistics**: Total tests, average/min/max deviation
- **Time Statistics**: Average, min, max, and percentiles (p50, p75, p90, p99)
- **Deviation by Custom Fields**: Average, min, max deviation grouped by each custom column
- **Detailed Results Table**:
  - All input and output columns
  - Deviation percentages
  - Expandable rows to view full content
  - Resizable columns
  - Clickable agent session links
  - Metric scores

### Interactive Features:
- Click any row to expand/collapse all content
- Drag column borders to resize
- Hover over Test ID for full name tooltip
- Click session links to view agent execution details
- Responsive design with Tailwind CSS

## Adding New Test Cases

To add new test cases:

### For Eval Mode:
1. Open or create `tests/data_sets/eval/{agent_name}.csv`
2. Add a new row with all required columns: `id`, `user_query`, `expected_output`, `acceptance_criteria`
3. Optionally add `threshold` (defaults to 0.5 if not specified)
4. Add any custom columns for categorization (e.g., `category`, `complexity`)
5. Save the file and run eval tests

### For Benchmark Mode:
1. Open or create `tests/data_sets/benchmark/{agent_name}.csv`
2. Add a new row with all required columns: `id`, `user_query`, `expected_output`, `acceptance_criteria`
3. Note: `threshold` is always 1.0 for benchmark mode
4. Add any custom columns for categorization
5. Save the file and run benchmark tests

### Best Practices:
- Use descriptive IDs (e.g., `create_customer_api`, `list_active_subscriptions`)
- Keep expected outputs concise but complete
- Write clear acceptance criteria that explain what makes a good response
- Use custom columns to organize tests by feature, complexity, version, etc.
- Ensure CSV is properly formatted (escape quotes, handle multiline content)
- Add context fields using `context.` prefix when needed
- Use `additional_system_instructions` for agent-specific guidance


## Metrics and Evaluation

The testing framework uses DeepEval for evaluating agent responses:

### Default Metric
- **GEval**: Custom GEval metric with correctness evaluation
- Scores range from 0 to 1 (higher is better)
- Evaluation approach depends on whether acceptance criteria is provided:
  - **With acceptance criteria**: Uses 75/25 weighting with rubric-based scoring
  - **Without acceptance criteria**: Standard expected output comparison

### Acceptance Criteria Evaluation

When acceptance criteria is provided in the CSV, the evaluation uses a **75/25 weighting system**:

| Component | Weight | Description |
|-----------|--------|-------------|
| Acceptance Criteria Compliance | 75% | PRIMARY - Each criteria item must be met |
| Expected Output Alignment | 25% | SECONDARY - Core content should align |

**Strict Scoring Rules:**
- If ANY "MUST" criteria is not met → score capped at 0.5
- If ANY "must NOT" or "Does NOT" criteria is violated → score must be 0.3 or lower
- Missing required documentation links → score capped at 0.4

**Without Acceptance Criteria:**
When no acceptance criteria is provided, evaluation focuses entirely on expected output comparison:
- Identifies key points from expected output
- Checks if each key point is present in actual output
- Scores based on proportion of key points correctly covered

### Rubric Scoring

When acceptance criteria is present, a 5-tier rubric system is used for nuanced scoring:

| Score Range | Outcome |
|-------------|---------|
| 0-2 | Fails critical requirements: fundamentally incorrect, contradicts expected output, or violates "must NOT" criteria |
| 3-5 | Misses multiple requirements from expected output or acceptance criteria |
| 6-7 | Captures core content but misses 1-2 important elements |
| 8-9 | Meets most requirements with only minor differences in style or detail |
| 10 | Fully aligned with expected output and compliant with all acceptance criteria |

### Threshold Behavior

#### Eval Mode:
- Each test case can specify its own `threshold` value (0-1)
- If not specified, defaults to 0.5
- Test passes if metric score >= threshold
- Used for pass/fail determination

#### Benchmark Mode:
- Threshold is always fixed at 1.0
- Focus is on measuring deviation from perfect score
- Deviation = (threshold - score) × 100
- Negative deviation means score exceeded threshold (better than expected)
- Positive deviation means score below threshold (room for improvement)

### Evaluation Process

1. Agent receives the user query and generates a response
2. System determines evaluation approach based on acceptance criteria:
   - **With acceptance criteria**: Uses rubric + evaluation steps + 75/25 weighting
   - **Without acceptance criteria**: Standard GEval comparison against expected output
3. GEval metric evaluates the response against:
   - Expected output
   - Acceptance criteria (if provided)
   - Any additional context
4. Score is compared to threshold
5. Results include:
   - Metric score
   - Pass/fail status (eval mode) or deviation (benchmark mode)
   - Execution time
   - Agent session URL for debugging
   - Detailed reason for failure (if applicable)

## CSV Validation

The testing framework includes automatic CSV validation to catch errors early:

### Validation Rules:
1. **Required Columns**: Must have `id`, `user_query` (or `user_input`), `expected_output` (or `expected_answer`), `acceptance_criteria`
2. **No Empty Values**: Required columns cannot have empty values
3. **Unique IDs**: All test case IDs must be unique
4. **Valid Threshold**: If specified, threshold must be a number between 0 and 1
5. **Proper CSV Format**: File must be valid CSV with proper escaping

### Validation Errors:
- If validation fails, no tests will run
- No results or report files will be generated
- Error messages will clearly indicate what needs to be fixed

## Troubleshooting

### Common Issues

1. **Connection Errors**: Ensure the API server is running and accessible at the specified host
2. **Timeout Errors**: Tests have a timeout limit. Complex queries may need optimization
3. **CSV Validation Errors**: Check that all required columns are present and properly formatted
4. **Missing Test Files**: Verify CSV files exist in `tests/data_sets/eval/` or `tests/data_sets/benchmark/`
5. **Threshold Issues**: 
   - Eval mode: Ensure threshold is between 0 and 1
   - Benchmark mode: Threshold is automatically set to 1.0

### Debug Tips

- Use `--verbose` flag for detailed output including API responses
- Check API logs for server-side errors
- Validate CSV format (use a CSV validator or open in Excel/Google Sheets)
- Ensure agent names match the CSV filename (without .csv extension)
- Check `agent_results/` folder for generated reports
- Click agent session URLs in HTML reports to debug specific test failures
- Review breakdown statistics to identify patterns in failures
