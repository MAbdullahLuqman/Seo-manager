import {
  cert,
  applicationDefault,
  getApp,
  getApps,
  initializeApp,
  type App,
  type ServiceAccount,
} from "firebase-admin/app";
import { getAuth, type Auth } from "firebase-admin/auth";
import { getFirestore, type Firestore } from "firebase-admin/firestore";
import { readFileSync } from "node:fs";

function getServiceAccount(): ServiceAccount {
  const serviceAccountPath = process.env.FIREBASE_SERVICE_ACCOUNT_PATH;
  const rawServiceAccount = serviceAccountPath
    ? readFileSync(serviceAccountPath, "utf8")
    : process.env.FIREBASE_SERVICE_ACCOUNT_KEY;

  if (!rawServiceAccount) {
    throw new Error(
      "Missing FIREBASE_SERVICE_ACCOUNT_KEY or FIREBASE_SERVICE_ACCOUNT_PATH environment variable.",
    );
  }

  try {
    const serviceAccount = JSON.parse(rawServiceAccount) as ServiceAccount & {
      private_key?: string;
    };

    if (serviceAccount.private_key) {
      serviceAccount.private_key = serviceAccount.private_key.replace(/\\n/g, "\n");
    }

    return serviceAccount;
  } catch (error) {
    throw new Error(
      "FIREBASE_SERVICE_ACCOUNT_KEY must be a valid Firebase service account JSON string.",
      {
        cause: error,
      },
    );
  }
}

export function getFirebaseAdminApp(): App {
  if (getApps().length) {
    return getApp();
  }

  if (!process.env.FIREBASE_SERVICE_ACCOUNT_KEY && !process.env.FIREBASE_SERVICE_ACCOUNT_PATH) {
    const projectId = process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID;

    return initializeApp({
      credential: applicationDefault(),
      ...(projectId ? { projectId } : {}),
    });
  }

  return initializeApp({
    credential: cert(getServiceAccount()),
  });
}

export function getFirebaseAdminAuth(): Auth {
  return getAuth(getFirebaseAdminApp());
}

export function getFirebaseAdminDb(): Firestore {
  return getFirestore(getFirebaseAdminApp());
}
