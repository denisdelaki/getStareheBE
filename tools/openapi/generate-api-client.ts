import { generate } from 'openapi-typescript-codegen';
import { resolve } from 'node:path';
import { openApiConfig } from './openapi.config';

async function run(): Promise<void> {
  const schemaUrl =
    process.env.GETSTAREHE_OPENAPI_SCHEMA_URL ?? openApiConfig.schemaUrl;
  const output = resolve(process.cwd(), openApiConfig.outputDirectory);

  await generate({
    input: schemaUrl,
    output,
    exportCore: true,
    exportServices: true,
    exportModels: true,
    useUnionTypes: true,
  });

  console.log(`Generated API client from ${schemaUrl} into ${output}`);
}

run().catch((error: unknown) => {
  console.error(
    'Failed to generate API client. Ensure Django OpenAPI schema is reachable.',
  );
  throw error;
});
