/**
 * Sample starter code templates for all 8 supported project types.
 * Each template includes realistic security, performance, logic, or maintainability patterns.
 */
export const STARTER_CODE = {
  python: `import os
import hashlib

def authenticate_user(username, password):
    # Security: Hardcoded secret key
    secret_key = "super_secret_production_key_12345"
    
    # Bug: Unused variable
    debug_mode = True
    
    # Performance: O(N^2) nested lookup
    user_records = [{"id": i, "name": f"user_{i}"} for i in range(100)]
    matching_users = []
    for user in user_records:
        for query_char in username:
            if query_char in user["name"]:
                matching_users.append(user)
    
    # Security: Insecure MD5 hashing
    token = hashlib.md5(password.encode()).hexdigest()
    
    # Bug: Bare except handler
    try:
        session = {"user": username, "token": token}
    except:
        pass
        
    return session
`,

  javascript: `// Authentication & User Rendering Service
function renderUserProfile(userData, rawInput) {
    var role = userData.role;

    // Security: XSS vulnerability via innerHTML
    var container = document.getElementById("profile-container");
    container.innerHTML = "<h3>Welcome, " + rawInput + "</h3>";

    // Bug: Loose equality comparison
    if (role == "admin") {
        // Security: Arbitrary code execution via eval
        eval("initAdminPanel()");
    }

    var permissions = ["read", "write", "execute"];
    for (var i = 0; i < permissions.length; i++) {
        if (permissions[i] == "write") {
            debugger;
        }
    }
    return true;
}
`,

  react: `import React, { useEffect, useState } from 'react';

export function UserProfileCard({ users, bioHtml }) {
  const [refreshCount, setRefreshCount] = useState(0);

  // Performance Bug: Missing dependency array causes infinite render loop
  useEffect(() => {
    setRefreshCount(refreshCount + 1);
  });

  const handleSort = () => {
    // Bug: Direct in-place array mutation
    users.sort((a, b) => a.name.localeCompare(b.name));
  };

  return (
    <div className="card">
      <button onClick={handleSort}>Sort Users ({refreshCount})</button>
      {/* Security: Unsafe HTML injection */}
      <div dangerouslySetInnerHTML={{ __html: bioHtml }} />
      <ul>
        {users.map((user, index) => (
          <li key={index}>{user.name}</li>
        ))}
      </ul>
    </div>
  );
}
`,

  nodejs: `const express = require('express');
const fs = require('fs');
const { exec } = require('child_process');

const app = express();
app.use(express.json());

// Security: OS Command Injection, Path Traversal, & Blocking Sync I/O
app.get('/api/report', (req, res) => {
  const fileName = req.query.file;
  const content = fs.readFileSync('/var/reports/' + fileName, 'utf8');

  exec('wc -l ' + fileName, (err, stdout) => {
    if (err) {
      return res.status(500).send(req.query.file);
    }
    res.json({ lines: stdout, content });
  });
});

module.exports = app;
`,

  mern: `const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');

const app = express();
app.use(cors()); // Security: Unrestricted CORS wildcard
app.use(express.json());

// Security: Hardcoded MongoDB credentials
mongoose.connect('mongodb+srv://admin:SecretPass123@cluster0.mongodb.net/mern_app');

const User = mongoose.model('User', new mongoose.Schema({ email: String, password: String }));

// Security: NoSQL Injection + Unhandled Async Route + Missing .lean()
app.post('/api/users/login', async (req, res) => {
  const user = await User.findOne(req.body);
  res.json({ user });
});

module.exports = app;
`,

  java: `public class PaymentProcessor {
    // Security: Hardcoded API secret token
    private static final String API_SECRET = "sk_live_9837492837492384";

    public boolean processTransaction(String orderId, String clientCurrency) {
        System.out.println("Processing transaction for order: " + orderId);

        // Bug: String reference equality check using ==
        if (clientCurrency == "USD") {
            try {
                return true;
            } catch (Exception e) {
                // Bug: Silent empty catch block
            }
        }
        return false;
    }
}
`,

  c: `#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void process_input(char *user_input) {
    char buffer[32];

    // Security: Banned gets() & unbounded strcpy() (CWE-120 / CWE-242)
    gets(buffer);
    strcpy(buffer, user_input);

    // Security: Format string vulnerability (CWE-134)
    printf(user_input);

    // Bug: Heap allocation without NULL check or free()
    char *temp = (char *)malloc(128);
    temp[0] = 'A';
}

int main() {
    process_input("sample");
    return 0;
}
`,

  cpp: `#include <iostream>
#include <cstring>

class BufferManager {
public:
    void copyUserData(const char* userInput) {
        char localBuffer[32];
        // Security: Unbounded strcpy call
        strcpy(localBuffer, userInput);

        // Style: Legacy NULL pointer comparison
        int* debugHandle = NULL;
        if (debugHandle == NULL) {
            std::cout << "Debug handle unassigned" << std::endl;
        }

        // Maintainability: Raw new allocation without RAII wrapper
        int* rawData = new int[100];
    }
};

int main() {
    BufferManager manager;
    manager.copyUserData("SafeInitialData");
    return 0;
}
`,
};
