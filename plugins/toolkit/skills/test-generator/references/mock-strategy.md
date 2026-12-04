# Mock Strategy (Language-Agnostic)

Read this before generating any mocks. It defines what to mock, what to let run for real, and how to size tests for passthrough vs. logic-bearing handlers.

## Forbidden Pattern: Mocking the Layer Under Test

Never mock the layer you're testing. If you mock the service in a service test, you're testing nothing.

```
// FORBIDDEN: Service is fully mocked — business logic changes go undetected
test 'get user':
  userService.getMe = mock(returns: mockUser)   // bypasses all business logic
  result = controller.getMe(request)
  assert result == mockUser                      // just confirms mock returns mock

// FORBIDDEN: Repository is mocked — query logic changes go undetected
test 'get data':
  repository.findOne = mock(returns: mockData)   // bypasses query logic
  result = service.getData(1)
  assert result.id == 1                          // input == output, proves nothing
```

**Why this is dangerous:** Business logic can be completely wrong and tests still pass. Bugs reach production undetected because mocks bypass every validation, transformation, and rule.

## Correct Pattern: Mock Only External Dependencies

Mock the layer BELOW the one under test. Let the actual business logic execute.

```
// CORRECT: External dependency mocked, business logic actually runs
test 'throws ConflictException when email already exists':
  repository.findByEmail = mock(returns: existingUser)   // external dep only
  assert service.createUser(dto, 1) throws ConflictException  // business rule verified

// CORRECT: Verifying actual computation happens correctly
test 'password is hashed before storage':
  repository.findByEmail = mock(returns: null)
  hashFunction.hash = mock(returns: hashedPassword)
  repository.createWithAudit = mock(returns: mockUser)

  service.createUser(dto, 1)

  assert hashFunction.hash was called with (dto.password, 10)
  assert repository.createWithAudit was called with (
    object containing { password_hash: hashedPassword },
    ...
  )
```

## Layer-Specific Mock Rules

| Layer          | Mock Target                                    | Execute For Real                                                      | Verify                               |
| -------------- | ---------------------------------------------- | --------------------------------------------------------------------- | ------------------------------------ |
| **Controller** | Service                                        | Controller logic (param extraction, transformation, response mapping) | Correct params passed to Service     |
| **Service**    | Repository, external APIs                      | Service business logic                                                | Business rules correctly implemented |
| **Repository** | Prefer none (use real DB, e.g. Testcontainers) | Repository query logic                                                | Queries return correct data          |

## Handler Passthrough Test Value Assessment

Determine whether a handler/controller method is **Passthrough** (thin delegation) or **Has Logic** (real processing), and prohibit redundant tests for Passthrough methods.

### Passthrough Definition

The method body only delegates to a service/use-case with no transformation, extraction, or branching:

```
// Passthrough: no transformation, branching, or extraction
handler getList(query):
  return service.getList(query)

handler create(dto):
  return service.create(dto)
```

### Has Logic Indicators (any one makes it NOT Passthrough)

| Indicator                       | Examples                                                     |
| -------------------------------- | ------------------------------------------------------------ |
| **Type conversion**             | `Number(param)`, `parseInt()`, pipe-based parsing            |
| **Auth/context extraction**     | Extracting user ID from token/session and passing to service |
| **Raw request access**          | Reading cookies, headers, or request body manually           |
| **Conditional branching**       | `if/else`, `switch`, early returns based on input             |
| **Response manipulation**       | Setting cookies, custom status codes, streaming               |
| **Multi-service orchestration** | Calling multiple services and combining results               |

### Test Generation Rules

| Type            | Unit Tests                   | What to Verify                                                                                                                 |
| --------------- | ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **Passthrough** | At most 1 (delegation check) | Service method called with correct args. Input-variant tests (e.g., "update name only", "update phone only") are **forbidden** |
| **Has Logic**   | Per-branch tests             | Type conversion, parameter extraction, conditional branching, response manipulation                                            |

### Forbidden: Input-Variant Tests for Passthrough Methods

```
// FORBIDDEN: Multiple tests for a passthrough — each just confirms mock-in → mock-out
describe('updateUser (passthrough)')
  test 'update name only':
    service.updateUser = mock(returns: updated)
    handler.updateUser(1, { name: 'new' })
    assert service called with (1, { name: 'new' })   // proves nothing new

  test 'update phone only':
    service.updateUser = mock(returns: updated)
    handler.updateUser(1, { phone: '010' })
    assert service called with (1, { phone: '010' })   // same passthrough, no added value

// CORRECT: Single delegation test for passthrough
describe('updateUser (passthrough)')
  test 'delegates to service with correct args':
    service.updateUser = mock(returns: updated)
    handler.updateUser(1, dto)
    assert service.updateUser called once with (1, dto)
```

### Correct: Per-Branch Tests for Has-Logic Methods

```
// CORRECT: Handler has real logic — test each branch
describe('getMe (has logic: extracts user_id from auth context)')
  test 'converts user_id to number and passes to service':
    user = { user_id: '42' }
    service.getMe = mock(returns: mockUser)
    handler.getMe(user)
    assert service.getMe called with (42)  // Number() conversion verified

  test 'throws when user_id is missing':
    user = { user_id: undefined }
    assert handler.getMe(user) throws
```

## Mandatory Test Validation Checklist

Before finalizing any generated test, verify:

1. **What real logic does this test verify?**
   It must verify an actual business rule, calculation, or transformation — not just that a mock returns what it was told to return.

2. **If the business logic changes incorrectly, will this test fail?**
   If excessive mocking prevents detection of logic changes, the test is useless.

3. **If you remove the mocks, does the test break for the right reason?**
   Mocks exist ONLY to isolate external dependencies (DB, APIs, filesystem). The test subject's own logic must execute for real.

## Authorization & Permission Testing

```
// FORBIDDEN: Testing structurally guaranteed behavior with unit tests
test 'uses user_id from token':
  service.getMe = mock(returns: mockUser)
  result = controller.getMe(request)
  assert result.user_id == 1   // proves nothing about actual auth

// CORRECT: E2E test for real auth flow
test 'returns 401 for invalid token':
  response = httpClient.get('/v1/users/me')
    .header('Authorization', 'Bearer invalid-token')
  assert response.status == 401

// CORRECT: Unit test when real permission logic exists
test 'non-ADMIN user modifying another user throws 403':
  normalUser = { user_id: 1, role: 'USER' }
  repository.findOne = mock(returns: otherUser)
  assert service.updateUser(normalUser, 2, dto) throws ForbiddenException
```

**Rule:** Unit-test permission logic only when there's actual branching logic to verify. For auth enforcement that's structurally guaranteed by middleware/framework, use E2E tests instead.
