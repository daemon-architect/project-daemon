# Controller identity recovery entry points

The current [native rotation](../../../../enterprise-runtime-acceptance/rotating-restores/NATIVE-IDENTITY.md) performs identity comparison inside every CTRL test. `launch_identity_acceptance.py` delegates to that exact worker and supports a nonoperational source/date preflight. No detached observer is started. The retained `.in` observer describes the historical one-shot acceptance before integration; its old source/date assumptions are not a current recurring service or installation instruction.
