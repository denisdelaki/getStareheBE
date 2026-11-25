export const openApiConfig = {
  schemaUrl:
    process.env.GETSTAREHE_OPENAPI_SCHEMA_URL ??
    'http://localhost:8000/api/schema/',
  outputDirectory: 'libs/shared/api-client/generated',
};
