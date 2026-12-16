# Contributing

Thank you for your interest in contributing to the E-commerce Management System.

This project is developed as a learning and portfolio application. Contributions should favour clarity, correctness, and maintainability over unnecessary complexity.

## Before making a change

1. Read the project [README](README.md).
2. Review the relevant documents in `docs/`.
3. Check whether the feature or issue is already being worked on.
4. For a significant change, write down the expected behaviour before coding.

## Suggested workflow

1. Create a focused branch from the main development branch.
2. Make a small, logically grouped change.
3. Add or update tests for changed behaviour.
4. Run the relevant test suite and code-quality checks.
5. Update documentation when behaviour, setup, or API contracts change.
6. Open a pull request with a clear description.

Suggested branch names:

- `feature/product-crud`
- `feature/customer-addresses`
- `fix/cart-quantity-validation`
- `docs/update-local-setup`

## Code expectations

### Python / Django

- Follow PEP 8 and use clear, descriptive names.
- Keep views focused on HTTP concerns.
- Put reusable business rules in appropriate application/service functions.
- Validate incoming data with serializers and model constraints where appropriate.
- Use Django ORM rather than constructing SQL strings for ordinary queries.
- Use database transactions for operations that must succeed or fail together.
- Keep Python dependencies in the single root `requirements.txt` file.
- Avoid premature abstractions.

### React

- Prefer small, reusable components.
- Organize code by feature under `frontend/src/features/` as the frontend grows.
- Keep API communication inside `frontend/src/services/` rather than inside presentation components.
- Handle loading, empty, success, and error states.
- Add Vitest + React Testing Library tests for key components, forms, and route guards.
- Do not treat frontend checks as a replacement for backend validation or authorization.

## Tests

- Add tests for new business rules and API behaviour.
- Include permission tests for protected resources.
- Include regression tests when fixing defects.
- Use synthetic test data.
- Do not make tests depend on production services or real customer information.

See [Testing Strategy](docs/testing-strategy.md).

## Pull request checklist

- [ ] The change has a clear purpose.
- [ ] Existing behaviour has not been unintentionally broken.
- [ ] Tests have been added or updated.
- [ ] Relevant tests pass locally.
- [ ] Documentation has been updated where needed.
- [ ] No secrets, credentials, or personal data are included.
- [ ] The code is understandable and can be explained by the author.

## Reporting a security concern

Do not publish credentials, exploitable details, or private user data in a public issue. For a real deployment, provide a private security-reporting channel before inviting public security reports.
