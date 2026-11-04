/**
 * Sample starter code templates for testing static analyzers and Gemini AI.
 * Each template includes intentional security, performance, or bug patterns.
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
    // Style: Legacy var declaration
    var role = userData.role;
    
    // Security: XSS vulnerability via innerHTML
    var container = document.getElementById("profile-container");
    container.innerHTML = "<h3>Welcome, " + rawInput + "</h3>";
    
    // Bug: Loose equality comparison
    if (role == "admin") {
        console.log("Admin session initiated");
        // Security: Arbitrary code execution via eval
        eval("initAdminPanel()");
    }
    
    // Performance: Unnecessary Array mutation
    var permissions = ["read", "write", "execute"];
    for (var i = 0; i < permissions.length; i++) {
        if (permissions[i] == "write") {
            debugger; // Maintainability: Leftover debugger statement
        }
    }
    
    return true;
}
`,

  java: `public class PaymentProcessor {
    // Security: Hardcoded API secret token
    private static final String API_SECRET = "sk_live_9837492837492384";

    public boolean processTransaction(String orderId, String clientCurrency) {
        // Maintainability: Standard output logging in production
        System.out.println("Processing transaction for order: " + orderId);

        // Bug: String reference equality check using ==
        if (clientCurrency == "USD") {
            try {
                // Transaction logic
                boolean status = true;
                return status;
            } catch (Exception e) {
                // Bug: Silent empty catch block
            }
        }
        return false;
    }
}
`,

  cpp: `#include <iostream>
#include <cstring>

class BufferManager {
public:
    void copyUserData(const char* userInput) {
        // Memory Safety: Fixed-size buffer vulnerable to overflow (CWE-120)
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
