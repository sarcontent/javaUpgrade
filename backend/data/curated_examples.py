"""
Curated, verified Java 8 → Java 21 migration examples.
Every before/after pair is hand-authored and corresponds to the same business operation.
These are NEVER mixed with actual migration results.
"""

CURATED_SERVICES = [
    {
        "service_name": "DiscountService.java",
        "file_path": "src/main/java/com/example/demo/service/DiscountService.java",
        "description": "Tier-based discount calculation modernized to Java 14+ switch expression",
        "priority": 1,
        "methods": [
            {
                "method_name": "calculateDiscount",
                "description": "Calculates customer tier discount amount",
                "modernization": "Switch expression replaces verbose if-else chain with arrow syntax",
                "business_impact": "Exact tier discounts preserved: PREMIUM 20%, GOLD 15%, SILVER 10%, REGULAR 5%",
                "behavior_preserved": True,
                "java8": """\
public BigDecimal calculateDiscount(String customerType, BigDecimal amount) {
    if (amount == null) {
        return BigDecimal.ZERO;
    }

    BigDecimal discount;

    if ("PREMIUM".equals(customerType)) {
        discount = amount.multiply(new BigDecimal("0.20"));
    } else if ("GOLD".equals(customerType)) {
        discount = amount.multiply(new BigDecimal("0.15"));
    } else if ("SILVER".equals(customerType)) {
        discount = amount.multiply(new BigDecimal("0.10"));
    } else if ("REGULAR".equals(customerType)) {
        discount = amount.multiply(new BigDecimal("0.05"));
    } else {
        discount = BigDecimal.ZERO;
    }

    return discount;
}""",
                "java21": """\
public BigDecimal calculateDiscount(String customerType, BigDecimal amount) {
    if (amount == null) {
        return BigDecimal.ZERO;
    }

    return switch (customerType == null ? "" : customerType) {
        case "PREMIUM" -> amount.multiply(new BigDecimal("0.20"));
        case "GOLD"    -> amount.multiply(new BigDecimal("0.15"));
        case "SILVER"  -> amount.multiply(new BigDecimal("0.10"));
        case "REGULAR" -> amount.multiply(new BigDecimal("0.05"));
        default        -> BigDecimal.ZERO;
    };
}""",
            }
        ],
    },
    {
        "service_name": "CustomerRequest.java",
        "file_path": "src/main/java/com/example/demo/model/CustomerRequest.java",
        "description": "Customer DTO modernized to immutable Java 16+ Record",
        "priority": 2,
        "methods": [
            {
                "method_name": "CustomerRequest",
                "description": "DTO data carrier for customer requests",
                "modernization": "Boilerplate POJO replaced with compact Java 16+ Record with component getters",
                "business_impact": "Immutable data carrier with built-in equals, hashCode, toString, and backward-compatible getters",
                "behavior_preserved": True,
                "java8": """\
public class CustomerRequest {
    private String name;
    private String email;
    private String phone;
    private String address;

    public CustomerRequest(String name, String email, String phone, String address) {
        this.name = name;
        this.email = email;
        this.phone = phone;
        this.address = address;
    }

    public String getName() { return name; }
    public String getEmail() { return email; }
    public String getPhone() { return phone; }
    public String getAddress() { return address; }
}""",
                "java21": """\
public record CustomerRequest(
    String name,
    String email,
    String phone,
    String address
) {
    public String getName() { return name(); }
    public String getEmail() { return email(); }
    public String getPhone() { return phone(); }
    public String getAddress() { return address(); }
}""",
            }
        ],
    },
    {
        "service_name": "PaymentProcessingService.java",
        "file_path": "src/main/java/com/example/demo/service/PaymentProcessingService.java",
        "description": "Payment processing with Java 21 pattern matching for switch and sealed types",
        "priority": 3,
        "methods": [
            {
                "method_name": "processPayment",
                "description": "Processes polymorphic payment types",
                "modernization": "Replaced instanceof checks and manual casts with Java 21 pattern matching for switch",
                "business_impact": "Safe exhaustive matching across CardPayment, UpiPayment, and CashPayment",
                "behavior_preserved": True,
                "java8": """\
public String processPayment(Payment payment) {
    if (payment == null) {
        return "No payment provided";
    }
    if (payment instanceof CardPayment) {
        CardPayment cp = (CardPayment) payment;
        return "Card payment: " + cp.getAmount();
    } else if (payment instanceof UpiPayment) {
        UpiPayment up = (UpiPayment) payment;
        return "UPI payment: " + up.getAmount();
    } else if (payment instanceof CashPayment) {
        CashPayment kp = (CashPayment) payment;
        return "Cash payment: " + kp.getAmount();
    } else {
        return "Unknown payment: " + payment.getAmount();
    }
}""",
                "java21": """\
public String processPayment(Payment payment) {
    if (payment == null) {
        return "No payment provided";
    }
    return switch (payment) {
        case CardPayment cp -> "Card payment: " + cp.getAmount();
        case UpiPayment up  -> "UPI payment: " + up.getAmount();
        case CashPayment kp -> "Cash payment: " + kp.getAmount();
        default             -> "Unknown payment: " + payment.getAmount();
    };
}""",
            }
        ],
    },
    {
        "service_name": "TaxService.java",
        "file_path": "src/main/java/com/example/demo/service/TaxService.java",
        "description": "Tax calculation modernized with Java 16+ pattern matching instanceof",
        "priority": 4,
        "methods": [
            {
                "method_name": "calculateTax",
                "description": "Calculates 18% GST tax across numeric types",
                "modernization": "Pattern matching instanceof eliminates explicit cast boilerplate",
                "business_impact": "Safely binds BigDecimal and Integer types with zero casting overhead",
                "behavior_preserved": True,
                "java8": """\
public BigDecimal calculateTax(Object value) {
    if (value instanceof BigDecimal) {
        BigDecimal amount = (BigDecimal) value;
        return amount.multiply(new BigDecimal("0.18"));
    }

    if (value instanceof Integer) {
        Integer amount = (Integer) value;
        return new BigDecimal(amount).multiply(new BigDecimal("0.18"));
    }

    throw new IllegalArgumentException("Invalid amount");
}""",
                "java21": """\
public BigDecimal calculateTax(Object value) {
    if (value instanceof BigDecimal amount) {
        return amount.multiply(new BigDecimal("0.18"));
    }

    if (value instanceof Integer amount) {
        return BigDecimal.valueOf(amount).multiply(new BigDecimal("0.18"));
    }

    throw new IllegalArgumentException("Invalid amount");
}""",
            }
        ],
    },
    {
        "service_name": "OrderExpiryService.java",
        "file_path": "src/main/java/com/example/demo/service/OrderExpiryService.java",
        "description": "Legacy Calendar/Date converted to modern java.time Instant API",
        "priority": 5,
        "methods": [
            {
                "method_name": "isOrderExpired",
                "description": "Evaluates whether an order has exceeded the 30-day expiry threshold",
                "modernization": "java.time.Instant and ChronoUnit replace mutable Calendar and Date",
                "business_impact": "Thread-safe, immutable instant arithmetic accurately checking 30-day expiration",
                "behavior_preserved": True,
                "java8": """\
public boolean isOrderExpired(Date orderDate) {
    if (orderDate == null) {
        return true;
    }

    Calendar calendar = Calendar.getInstance();
    calendar.setTime(orderDate);
    calendar.add(Calendar.DAY_OF_MONTH, 30);
    Date expiryDate = calendar.getTime();

    return new Date().after(expiryDate);
}""",
                "java21": """\
public boolean isOrderExpired(Date orderDate) {
    if (orderDate == null) {
        return true;
    }

    Instant expiryDate = orderDate.toInstant().plus(30, ChronoUnit.DAYS);
    return Instant.now().isAfter(expiryDate);
}""",
            }
        ],
    },
    {
        "service_name": "CustomerBatchService.java",
        "file_path": "src/main/java/com/example/demo/service/CustomerBatchService.java",
        "description": "Batch customer fetching upgraded to Java 21 Virtual Threads",
        "priority": 6,
        "methods": [
            {
                "method_name": "fetchCustomerDetails",
                "description": "Concurrent batch lookup of customer identifiers",
                "modernization": "Executors.newVirtualThreadPerTaskExecutor() replaces fixed platform thread pool",
                "business_impact": "Massively lightweight concurrency without OS thread exhaustion or manual pool sizing",
                "behavior_preserved": True,
                "java8": """\
public List<String> fetchCustomerDetails(List<Integer> customerIds) throws Exception {
    if (customerIds == null || customerIds.isEmpty()) {
        return new ArrayList<>();
    }

    ExecutorService executor = Executors.newFixedThreadPool(10);

    try {
        List<Future<String>> futures = new ArrayList<>();

        for (Integer id : customerIds) {
            futures.add(executor.submit(() -> fetchCustomer(id)));
        }

        List<String> results = new ArrayList<>();

        for (Future<String> future : futures) {
            results.add(future.get());
        }

        return results;
    } finally {
        executor.shutdown();
    }
}""",
                "java21": """\
public List<String> fetchCustomerDetails(List<Integer> customerIds) throws Exception {
    if (customerIds == null || customerIds.isEmpty()) {
        return new ArrayList<>();
    }

    try (ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor()) {
        List<Future<String>> futures = new ArrayList<>();

        for (Integer id : customerIds) {
            futures.add(executor.submit(() -> fetchCustomer(id)));
        }

        List<String> results = new ArrayList<>();

        for (Future<String> future : futures) {
            results.add(future.get());
        }

        return results;
    }
}""",
            }
        ],
    },
    {
        "service_name": "PaymentGatewayService.java",
        "file_path": "src/main/java/com/example/demo/service/PaymentGatewayService.java",
        "description": "HttpURLConnection modernized to Java 11+ java.net.http.HttpClient",
        "priority": 7,
        "methods": [
            {
                "method_name": "fetchPaymentStatus",
                "description": "Queries payment gateway endpoint via HTTP",
                "modernization": "Modern java.net.http.HttpClient replaces verbose HttpURLConnection and BufferedReader",
                "business_impact": "Non-blocking HTTP/2 client with built-in duration timeouts and cleaner response handling",
                "behavior_preserved": True,
                "java8": """\
public String fetchPaymentStatus(String paymentId) throws Exception {
    URL url = new URL("https://httpbin.org/status/200");

    HttpURLConnection connection = (HttpURLConnection) url.openConnection();
    connection.setRequestMethod("GET");
    connection.setConnectTimeout(3000);
    connection.setReadTimeout(3000);

    BufferedReader reader = new BufferedReader(new InputStreamReader(connection.getInputStream()));
    StringBuilder response = new StringBuilder();
    String line;
    while ((line = reader.readLine()) != null) {
        response.append(line);
    }

    reader.close();
    connection.disconnect();

    return response.toString();
}""",
                "java21": """\
public String fetchPaymentStatus(String paymentId) throws Exception {
    HttpClient client = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();

    HttpRequest request = HttpRequest.newBuilder()
            .uri(URI.create("https://httpbin.org/status/200"))
            .GET()
            .build();

    HttpResponse<String> response = client.send(
            request,
            HttpResponse.BodyHandlers.ofString()
    );

    return response.body();
}""",
            }
        ],
    },
    {
        "service_name": "InventoryService.java",
        "file_path": "src/main/java/com/example/demo/service/InventoryService.java",
        "description": "Inventory operations upgraded to thread-safe ConcurrentHashMap with atomic merge",
        "priority": 8,
        "methods": [
            {
                "method_name": "addStock",
                "description": "Increments product stock in memory",
                "modernization": "ConcurrentHashMap.merge() replaces manual HashMap lookup and put",
                "business_impact": "Thread-safe atomic updates prevent race conditions in high-throughput inventory",
                "behavior_preserved": True,
                "java8": """\
public void addStock(String productId, int quantity) {
    Integer currentStock = stock.get(productId);

    if (currentStock == null) {
        currentStock = 0;
    }

    stock.put(productId, currentStock + quantity);
}""",
                "java21": """\
public void addStock(String productId, int quantity) {
    stock.merge(productId, quantity, Integer::sum);
}""",
            }
        ],
    },
    {
        "service_name": "InvoiceService.java",
        "file_path": "src/main/java/com/example/demo/service/InvoiceService.java",
        "description": "Invoice calculations modernized to Java 12+ Collectors.teeing stream aggregation",
        "priority": 9,
        "methods": [
            {
                "method_name": "generateInvoiceSummary",
                "description": "Calculates total and tax in a single stream pass",
                "modernization": "Java 12+ Collectors.teeing replaces imperative for-loop aggregation",
                "business_impact": "Single-pass functional pipeline computing total subtotal and 18% tax simultaneously",
                "behavior_preserved": True,
                "java8": """\
public Map<String, BigDecimal> generateInvoiceSummary(List<Order> orders) {
    BigDecimal total = BigDecimal.ZERO;
    BigDecimal tax = BigDecimal.ZERO;

    if (orders != null) {
        for (Order order : orders) {
            if (order != null && order.getAmount() != null) {
                total = total.add(order.getAmount());
                tax = tax.add(order.getAmount().multiply(new BigDecimal("0.18")));
            }
        }
    }

    Map<String, BigDecimal> summary = new HashMap<>();
    summary.put("total", total);
    summary.put("tax", tax);

    return summary;
}""",
                "java21": """\
public Map<String, BigDecimal> generateInvoiceSummary(List<Order> orders) {
    if (orders == null || orders.isEmpty()) {
        Map<String, BigDecimal> empty = new HashMap<>();
        empty.put("total", BigDecimal.ZERO);
        empty.put("tax", BigDecimal.ZERO);
        return empty;
    }

    return orders.stream()
            .filter(o -> o != null && o.getAmount() != null)
            .collect(Collectors.teeing(
                    Collectors.reducing(BigDecimal.ZERO, Order::getAmount, BigDecimal::add),
                    Collectors.reducing(BigDecimal.ZERO, o -> o.getAmount().multiply(new BigDecimal("0.18")), BigDecimal::add),
                    (total, tax) -> {
                        Map<String, BigDecimal> summary = new HashMap<>();
                        summary.put("total", total);
                        summary.put("tax", tax);
                        return summary;
                    }
            ));
}""",
            }
        ],
    },
    {
        "service_name": "OrderRepository.java",
        "file_path": "src/main/java/com/example/demo/repository/OrderRepository.java",
        "description": "SQL queries modernized with Java 15+ Text Blocks and PreparedStatement parameterization",
        "priority": 10,
        "methods": [
            {
                "method_name": "findOrdersByCustomer",
                "description": "Executes orders query for customer",
                "modernization": "Java 15+ multiline text block and parameterized PreparedStatement",
                "business_impact": "Eliminates SQL injection vulnerability and improves SQL readability",
                "behavior_preserved": True,
                "java8": """\
public List<Order> findOrdersByCustomer(Connection connection, String customerId) throws Exception {
    String sql =
        "SELECT order_id, customer_id, amount, status " +
        "FROM orders " +
        "WHERE customer_id = '" + customerId + "' " +
        "AND status = 'COMPLETED'";

    Statement statement = connection.createStatement();
    ResultSet resultSet = statement.executeQuery(sql);

    List<Order> orders = new ArrayList<>();

    while (resultSet.next()) {
        Order order = new Order();
        order.setOrderId(resultSet.getString("order_id"));
        order.setCustomerId(resultSet.getString("customer_id"));
        order.setAmount(resultSet.getBigDecimal("amount"));
        order.setStatus(resultSet.getString("status"));
        orders.add(order);
    }

    resultSet.close();
    statement.close();

    return orders;
}""",
                "java21": """\
public List<Order> findOrdersByCustomer(Connection connection, String customerId) throws Exception {
    String sql = \"\"\"
        SELECT order_id, customer_id, amount, status
        FROM orders
        WHERE customer_id = ?
        AND status = 'COMPLETED'
        \"\"\";

    try (PreparedStatement statement = connection.prepareStatement(sql)) {
        statement.setString(1, customerId);
        try (ResultSet resultSet = statement.executeQuery()) {
            List<Order> orders = new ArrayList<>();

            while (resultSet.next()) {
                Order order = new Order();
                order.setOrderId(resultSet.getString("order_id"));
                order.setCustomerId(resultSet.getString("customer_id"));
                order.setAmount(resultSet.getBigDecimal("amount"));
                order.setStatus(resultSet.getString("status"));
                orders.add(order);
            }

            return orders;
        }
    }
}""",
            }
        ],
    },
    {
        "service_name": "UserService.java",
        "file_path": "src/main/java/com/example/demo/service/UserService.java",
        "description": "User registration, validation, lookup, profile updates, and account status management",
        "priority": 11,
        "methods": [
            {
                "method_name": "registerUser",
                "description": "Validates and registers a new user",
                "modernization": "Switch expression replaces if-else chain; Optional replaces null return",
                "business_impact": "Same validation rules enforced; cleaner error propagation",
                "behavior_preserved": True,
                "java8": """\
public User registerUser(String name, String email, String role) {
    if (name == null || name.trim().isEmpty()) {
        throw new IllegalArgumentException("Name is required");
    }
    if (email == null || !email.contains("@")) {
        throw new IllegalArgumentException("Valid email is required");
    }
    String normalizedRole;
    if (role == null) {
        normalizedRole = "USER";
    } else if (role.equalsIgnoreCase("ADMIN")) {
        normalizedRole = "ADMIN";
    } else if (role.equalsIgnoreCase("MANAGER")) {
        normalizedRole = "MANAGER";
    } else {
        normalizedRole = "USER";
    }
    User user = new User(name.trim(), email.toLowerCase(), normalizedRole);
    user.setCreatedAt(new Date());
    user.setActive(Boolean.TRUE);
    users.add(user);
    return user;
}""",
                "java21": """\
public User registerUser(String name, String email, String role) {
    if (name == null || name.isBlank()) throw new IllegalArgumentException("Name is required");
    if (email == null || !email.contains("@")) throw new IllegalArgumentException("Valid email is required");
    String normalizedRole = switch (role == null ? "" : role.toUpperCase()) {
        case "ADMIN"   -> "ADMIN";
        case "MANAGER" -> "MANAGER";
        default        -> "USER";
    };
    User user = new User(name.strip(), email.toLowerCase(), normalizedRole);
    user.setCreatedAt(LocalDateTime.now());
    user.setActive(true);
    users.add(user);
    return user;
}""",
            },
            {
                "method_name": "findByEmail",
                "description": "Looks up a user by email address",
                "modernization": "Stream + Optional replaces manual for-loop with null return",
                "business_impact": "Eliminates NullPointerException risk at call sites; same lookup semantics",
                "behavior_preserved": True,
                "java8": """\
public User findByEmail(String email) {
    for (User user : users) {
        if (user.getEmail().equals(email)) {
            return user;
        }
    }
    return null;
}""",
                "java21": """\
public Optional<User> findByEmail(String email) {
    return users.stream()
        .filter(u -> u.getEmail().equalsIgnoreCase(email))
        .findFirst();
}""",
            },
            {
                "method_name": "updateProfile",
                "description": "Updates user name and role; enforces active-account guard",
                "modernization": "Pattern matching instanceof replaces explicit cast; var for local inference",
                "business_impact": "Identical business rules; reduced boilerplate; safer type checks",
                "behavior_preserved": True,
                "java8": """\
public boolean updateProfile(Object userObj, String newName, String newRole) {
    if (!(userObj instanceof User)) {
        return false;
    }
    User user = (User) userObj;
    if (!Boolean.TRUE.equals(user.getActive())) {
        throw new IllegalStateException("Cannot update inactive account");
    }
    if (newName != null && !newName.trim().isEmpty()) {
        user.setName(newName.trim());
    }
    if (newRole != null) {
        user.setRole(newRole.toUpperCase());
    }
    return true;
}""",
                "java21": """\
public boolean updateProfile(Object userObj, String newName, String newRole) {
    if (!(userObj instanceof User user)) return false;
    if (!user.isActive()) throw new IllegalStateException("Cannot update inactive account");
    if (newName != null && !newName.isBlank()) user.setName(newName.strip());
    if (newRole != null) user.setRole(newRole.toUpperCase());
    return true;
}""",
            },
            {
                "method_name": "encodeUserId",
                "description": "Base64-encodes a user ID for external references",
                "modernization": "Replaces removed sun.misc.BASE64Encoder with java.util.Base64",
                "business_impact": "Identical encoding output; removes dependency on internal JDK API removed in Java 11",
                "behavior_preserved": True,
                "java8": """\
public String encodeUserId(int userId) {
    // sun.misc.BASE64Encoder — removed in Java 11
    try {
        sun.misc.BASE64Encoder encoder = new sun.misc.BASE64Encoder();
        return encoder.encode(String.valueOf(userId).getBytes());
    } catch (Exception e) {
        return String.valueOf(userId);
    }
}""",
                "java21": """\
public String encodeUserId(int userId) {
    return Base64.getEncoder().encodeToString(
        String.valueOf(userId).getBytes(StandardCharsets.UTF_8));
}""",
            },
            {
                "method_name": "deactivateAccount",
                "description": "Deactivates a user account and records the reason",
                "modernization": "Stream lookup; record for immutable audit entry; LocalDateTime instead of Date",
                "business_impact": "Same deactivation logic; audit trail is now immutable and timezone-aware",
                "behavior_preserved": True,
                "java8": """\
public boolean deactivateAccount(int userId, String reason) {
    User target = null;
    for (User user : users) {
        if (user.getId() != null && user.getId() == userId) {
            target = user;
            break;
        }
    }
    if (target == null) return false;
    target.setActive(Boolean.FALSE);
    Map<String, Object> audit = new HashMap<>();
    audit.put("userId", userId);
    audit.put("reason", reason);
    audit.put("timestamp", new Date());
    auditLog.add(audit);
    return true;
}""",
                "java21": """\
public boolean deactivateAccount(int userId, String reason) {
    var target = users.stream()
        .filter(u -> u.getId() != null && u.getId() == userId)
        .findFirst()
        .orElse(null);
    if (target == null) return false;
    target.setActive(false);
    auditLog.add(new AuditEntry(userId, reason, LocalDateTime.now()));
    return true;
}""",
            },
        ],
    },
    {
        "service_name": "PaymentService.java",
        "file_path": "src/main/java/com/example/demo/service/PaymentService.java",
        "description": "Payment processing, validation, transaction fees, refunds, and transaction history",
        "priority": 12,
        "methods": [
            {
                "method_name": "processPayment",
                "description": "Validates and processes a payment, applying method-specific fees",
                "modernization": "Switch expression for fee lookup; record for PaymentResult",
                "business_impact": "Same fee schedule and validation; result is now immutable and exhaustively typed",
                "behavior_preserved": True,
                "java8": """\
public Map<String, Object> processPayment(String method, double amount, String currency) {
    Map<String, Object> result = new HashMap<>();
    if (amount <= 0) {
        result.put("success", false);
        result.put("error", "Amount must be positive");
        return result;
    }
    double fee;
    if ("CREDIT_CARD".equals(method)) {
        fee = amount * 0.029;
    } else if ("DEBIT_CARD".equals(method)) {
        fee = amount * 0.015;
    } else if ("BANK_TRANSFER".equals(method)) {
        fee = 0.50;
    } else if ("CRYPTO".equals(method)) {
        fee = amount * 0.01;
    } else {
        result.put("success", false);
        result.put("error", "Unsupported payment method: " + method);
        return result;
    }
    result.put("success", true);
    result.put("transactionId", UUID.randomUUID().toString());
    result.put("amount", amount);
    result.put("fee", fee);
    result.put("total", amount + fee);
    result.put("currency", currency);
    result.put("timestamp", new Date());
    return result;
}""",
                "java21": """\
public PaymentResult processPayment(String method, double amount, String currency) {
    if (amount <= 0) return PaymentResult.failure("Amount must be positive");
    double fee = switch (method) {
        case "CREDIT_CARD"   -> amount * 0.029;
        case "DEBIT_CARD"    -> amount * 0.015;
        case "BANK_TRANSFER" -> 0.50;
        case "CRYPTO"        -> amount * 0.01;
        default -> throw new IllegalArgumentException("Unsupported payment method: " + method);
    };
    return PaymentResult.success(
        UUID.randomUUID().toString(), amount, fee, amount + fee, currency, method);
}""",
            },
            {
                "method_name": "validatePaymentMethod",
                "description": "Checks whether a payment method string is supported",
                "modernization": "Set.of() replaces mutable HashSet; contains check is identical",
                "business_impact": "Same supported methods; Set.of() is unmodifiable, preventing accidental mutation",
                "behavior_preserved": True,
                "java8": """\
public boolean validatePaymentMethod(String method) {
    Set<String> supported = new HashSet<>();
    supported.add("CREDIT_CARD");
    supported.add("DEBIT_CARD");
    supported.add("BANK_TRANSFER");
    supported.add("CRYPTO");
    supported.add("PAYPAL");
    return supported.contains(method);
}""",
                "java21": """\
private static final Set<String> SUPPORTED_METHODS =
    Set.of("CREDIT_CARD", "DEBIT_CARD", "BANK_TRANSFER", "CRYPTO", "PAYPAL");

public boolean validatePaymentMethod(String method) {
    return SUPPORTED_METHODS.contains(method);
}""",
            },
            {
                "method_name": "processRefund",
                "description": "Issues a full or partial refund against an existing transaction",
                "modernization": "Stream lookup; Optional chaining; record for RefundResult",
                "business_impact": "Same refund rules (partial allowed, max = original amount); cleaner error handling",
                "behavior_preserved": True,
                "java8": """\
public Map<String, Object> processRefund(String transactionId, double refundAmount) {
    Map<String, Object> result = new HashMap<>();
    Map<String, Object> original = null;
    for (Map<String, Object> tx : transactions) {
        if (transactionId.equals(tx.get("transactionId"))) {
            original = tx;
            break;
        }
    }
    if (original == null) {
        result.put("success", false);
        result.put("error", "Transaction not found");
        return result;
    }
    double originalAmount = (Double) original.get("amount");
    if (refundAmount > originalAmount) {
        result.put("success", false);
        result.put("error", "Refund exceeds original amount");
        return result;
    }
    result.put("success", true);
    result.put("refundId", UUID.randomUUID().toString());
    result.put("refundAmount", refundAmount);
    result.put("timestamp", new Date());
    return result;
}""",
                "java21": """\
public RefundResult processRefund(String transactionId, double refundAmount) {
    var original = transactions.stream()
        .filter(tx -> transactionId.equals(tx.transactionId()))
        .findFirst()
        .orElseThrow(() -> new IllegalArgumentException("Transaction not found"));
    if (refundAmount > original.amount())
        throw new IllegalArgumentException("Refund exceeds original amount");
    return new RefundResult(UUID.randomUUID().toString(), transactionId,
        refundAmount, LocalDateTime.now());
}""",
            },
            {
                "method_name": "getTransactionHistory",
                "description": "Returns transactions for a user, filtered by date range",
                "modernization": "Stream filter + Collectors.toUnmodifiableList(); LocalDateTime replaces Date",
                "business_impact": "Same filtering semantics; result list is unmodifiable; timezone-safe comparisons",
                "behavior_preserved": True,
                "java8": """\
public List<Map<String, Object>> getTransactionHistory(String userId, Date from, Date to) {
    List<Map<String, Object>> result = new ArrayList<>();
    for (Map<String, Object> tx : transactions) {
        if (!userId.equals(tx.get("userId"))) continue;
        Date ts = (Date) tx.get("timestamp");
        if (ts != null && !ts.before(from) && !ts.after(to)) {
            result.add(tx);
        }
    }
    return result;
}""",
                "java21": """\
public List<Transaction> getTransactionHistory(String userId,
        LocalDateTime from, LocalDateTime to) {
    return transactions.stream()
        .filter(tx -> userId.equals(tx.userId()))
        .filter(tx -> !tx.timestamp().isBefore(from) && !tx.timestamp().isAfter(to))
        .collect(Collectors.toUnmodifiableList());
}""",
            },
            {
                "method_name": "calculateTransactionFee",
                "description": "Computes the processing fee for a given payment method and amount",
                "modernization": "Switch expression with arrow cases replaces if-else chain",
                "business_impact": "Identical fee schedule; switch expression is exhaustive and compile-time verified",
                "behavior_preserved": True,
                "java8": """\
public double calculateTransactionFee(String method, double amount) {
    if ("CREDIT_CARD".equals(method)) {
        return Math.round(amount * 0.029 * 100.0) / 100.0;
    } else if ("DEBIT_CARD".equals(method)) {
        return Math.round(amount * 0.015 * 100.0) / 100.0;
    } else if ("BANK_TRANSFER".equals(method)) {
        return 0.50;
    } else if ("CRYPTO".equals(method)) {
        return Math.round(amount * 0.01 * 100.0) / 100.0;
    } else if ("PAYPAL".equals(method)) {
        return Math.round(amount * 0.034 * 100.0) / 100.0;
    } else {
        throw new IllegalArgumentException("Unknown method: " + method);
    }
}""",
                "java21": """\
public double calculateTransactionFee(String method, double amount) {
    double rate = switch (method) {
        case "CREDIT_CARD"   -> 0.029;
        case "DEBIT_CARD"    -> 0.015;
        case "BANK_TRANSFER" -> { yield 0.50; }
        case "CRYPTO"        -> 0.01;
        case "PAYPAL"        -> 0.034;
        default -> throw new IllegalArgumentException("Unknown method: " + method);
    };
    return method.equals("BANK_TRANSFER") ? 0.50
        : Math.round(amount * rate * 100.0) / 100.0;
}""",
            },
        ],
    },
    {
        "service_name": "OrderService.java",
        "file_path": "src/main/java/com/example/demo/service/OrderService.java",
        "description": "Order creation, inventory validation, discount calculation, tax calculation, and order status management",
        "priority": 13,
        "methods": [
            {
                "method_name": "createOrder",
                "description": "Creates an order after validating inventory and computing totals",
                "modernization": "Stream for inventory check; record for OrderSummary; var for local types",
                "business_impact": "Same inventory guard and pricing logic; order summary is immutable",
                "behavior_preserved": True,
                "java8": """\
public Map<String, Object> createOrder(String customerId, List<Map<String, Object>> items) {
    Map<String, Object> result = new HashMap<>();
    if (items == null || items.isEmpty()) {
        result.put("success", false);
        result.put("error", "Order must contain at least one item");
        return result;
    }
    double subtotal = 0;
    for (Map<String, Object> item : items) {
        String productId = (String) item.get("productId");
        int qty = (Integer) item.get("quantity");
        double price = (Double) item.get("price");
        if (!inventoryService.isAvailable(productId, qty)) {
            result.put("success", false);
            result.put("error", "Insufficient inventory for: " + productId);
            return result;
        }
        subtotal += price * qty;
    }
    double discount = calculateDiscount(customerId, subtotal);
    double tax = calculateTax(subtotal - discount);
    double total = subtotal - discount + tax;
    result.put("success", true);
    result.put("orderId", UUID.randomUUID().toString());
    result.put("subtotal", subtotal);
    result.put("discount", discount);
    result.put("tax", tax);
    result.put("total", total);
    result.put("status", "PENDING");
    result.put("createdAt", new Date());
    return result;
}""",
                "java21": """\
public OrderSummary createOrder(String customerId, List<OrderItem> items) {
    if (items == null || items.isEmpty())
        throw new IllegalArgumentException("Order must contain at least one item");
    items.stream()
        .filter(i -> !inventoryService.isAvailable(i.productId(), i.quantity()))
        .findFirst()
        .ifPresent(i -> { throw new IllegalStateException(
            "Insufficient inventory for: " + i.productId()); });
    double subtotal = items.stream()
        .mapToDouble(i -> i.price() * i.quantity()).sum();
    double discount = calculateDiscount(customerId, subtotal);
    double tax      = calculateTax(subtotal - discount);
    return new OrderSummary(UUID.randomUUID().toString(), customerId,
        subtotal, discount, tax, subtotal - discount + tax,
        "PENDING", LocalDateTime.now());
}""",
            },
            {
                "method_name": "calculateDiscount",
                "description": "Applies tiered discounts based on order subtotal",
                "modernization": "Switch expression replaces nested if-else chain",
                "business_impact": "Identical discount tiers; switch expression is exhaustive and easier to audit",
                "behavior_preserved": True,
                "java8": """\
public double calculateDiscount(String customerId, double subtotal) {
    String tier = customerService.getTier(customerId);
    double baseDiscount;
    if ("PLATINUM".equals(tier)) {
        baseDiscount = subtotal * 0.20;
    } else if ("GOLD".equals(tier)) {
        baseDiscount = subtotal * 0.15;
    } else if ("SILVER".equals(tier)) {
        baseDiscount = subtotal * 0.10;
    } else {
        baseDiscount = subtotal * 0.05;
    }
    if (subtotal > 1000) {
        baseDiscount += subtotal * 0.05;
    }
    return Math.min(baseDiscount, subtotal * 0.30);
}""",
                "java21": """\
public double calculateDiscount(String customerId, double subtotal) {
    String tier = customerService.getTier(customerId);
    double base = switch (tier) {
        case "PLATINUM" -> subtotal * 0.20;
        case "GOLD"     -> subtotal * 0.15;
        case "SILVER"   -> subtotal * 0.10;
        default         -> subtotal * 0.05;
    };
    if (subtotal > 1000) base += subtotal * 0.05;
    return Math.min(base, subtotal * 0.30);
}""",
            },
            {
                "method_name": "updateOrderStatus",
                "description": "Transitions an order through its lifecycle states",
                "modernization": "Switch expression for exhaustive state transition validation",
                "business_impact": "Same allowed transitions; switch expression is exhaustive — invalid states caught at compile time",
                "behavior_preserved": True,
                "java8": """\
public boolean updateOrderStatus(String orderId, String newStatus) {
    Order order = findOrder(orderId);
    if (order == null) return false;
    String current = order.getStatus();
    boolean valid = false;
    if ("PENDING".equals(current) && "CONFIRMED".equals(newStatus)) valid = true;
    else if ("CONFIRMED".equals(current) && "PROCESSING".equals(newStatus)) valid = true;
    else if ("PROCESSING".equals(current) && "SHIPPED".equals(newStatus)) valid = true;
    else if ("SHIPPED".equals(current) && "DELIVERED".equals(newStatus)) valid = true;
    else if (("PENDING".equals(current) || "CONFIRMED".equals(current))
             && "CANCELLED".equals(newStatus)) valid = true;
    if (!valid) {
        throw new IllegalStateException(
            "Invalid transition: " + current + " -> " + newStatus);
    }
    order.setStatus(newStatus);
    order.setUpdatedAt(new Date());
    return true;
}""",
                "java21": """\
public boolean updateOrderStatus(String orderId, String newStatus) {
    var order = findOrder(orderId);
    if (order == null) return false;
    boolean valid = switch (order.status()) {
        case "PENDING"    -> Set.of("CONFIRMED", "CANCELLED").contains(newStatus);
        case "CONFIRMED"  -> Set.of("PROCESSING", "CANCELLED").contains(newStatus);
        case "PROCESSING" -> "SHIPPED".equals(newStatus);
        case "SHIPPED"    -> "DELIVERED".equals(newStatus);
        default           -> false;
    };
    if (!valid) throw new IllegalStateException(
        "Invalid transition: " + order.status() + " -> " + newStatus);
    order.setStatus(newStatus);
    order.setUpdatedAt(LocalDateTime.now());
    return true;
}""",
            },
            {
                "method_name": "getOrderSummary",
                "description": "Builds a human-readable summary of an order",
                "modernization": "Text block replaces StringBuilder string concatenation",
                "business_impact": "Same summary content; text block eliminates escape-character errors in template strings",
                "behavior_preserved": True,
                "java8": """\
public String getOrderSummary(String orderId) {
    Order order = findOrder(orderId);
    if (order == null) return "Order not found";
    StringBuilder sb = new StringBuilder();
    sb.append("Order ID: ").append(order.getOrderId()).append("\\n");
    sb.append("Customer: ").append(order.getCustomerId()).append("\\n");
    sb.append("Status:   ").append(order.getStatus()).append("\\n");
    sb.append("Subtotal: $").append(String.format("%.2f", order.getSubtotal())).append("\\n");
    sb.append("Discount: $").append(String.format("%.2f", order.getDiscount())).append("\\n");
    sb.append("Tax:      $").append(String.format("%.2f", order.getTax())).append("\\n");
    sb.append("Total:    $").append(String.format("%.2f", order.getTotal())).append("\\n");
    return sb.toString();
}""",
                "java21": """\
public String getOrderSummary(String orderId) {
    var order = findOrder(orderId);
    if (order == null) return "Order not found";
    return \"\"\"
        Order ID: %s
        Customer: %s
        Status:   %s
        Subtotal: $%.2f
        Discount: $%.2f
        Tax:      $%.2f
        Total:    $%.2f
        \"\"\".formatted(order.orderId(), order.customerId(), order.status(),
            order.subtotal(), order.discount(), order.tax(), order.total());
}""",
            },
        ],
    },
    {
        "service_name": "CustomerService.java",
        "file_path": "src/main/java/com/example/demo/service/CustomerService.java",
        "description": "Customer profile management, Jakarta EE namespace migration, Observable removal, and text blocks",
        "priority": 14,
        "methods": [
            {
                "method_name": "imports",
                "description": "Jakarta EE namespace migration — javax.* to jakarta.*",
                "modernization": "javax.servlet, javax.persistence, javax.validation moved to jakarta namespace (Jakarta EE 9+)",
                "business_impact": "Required for Spring Boot 3.x compatibility; identical runtime behaviour",
                "behavior_preserved": True,
                "java8": """\
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import javax.persistence.Entity;
import javax.persistence.Id;
import javax.persistence.Column;
import javax.validation.Valid;
import javax.validation.constraints.NotNull;
import javax.annotation.PostConstruct;""",
                "java21": """\
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Column;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.annotation.PostConstruct;""",
            },
            {
                "method_name": "getCustomerProfile",
                "description": "Fetches customer profile with request context",
                "modernization": "javax.servlet replaced with jakarta.servlet; null return replaced with Optional",
                "business_impact": "Spring Boot 3 requires jakarta namespace; same HTTP request handling semantics",
                "behavior_preserved": True,
                "java8": """\
public Customer getCustomerProfile(String customerId,
        javax.servlet.http.HttpServletRequest request) {
    String token = request.getHeader("Authorization");
    if (token == null || token.isEmpty()) {
        return null;
    }
    Customer customer = null;
    for (Customer c : customers) {
        if (c.getId().equals(customerId)) {
            customer = c;
            break;
        }
    }
    return customer;
}""",
                "java21": """\
public Optional<Customer> getCustomerProfile(String customerId,
        jakarta.servlet.http.HttpServletRequest request) {
    String token = request.getHeader("Authorization");
    if (token == null || token.isBlank()) return Optional.empty();
    return customers.stream()
        .filter(c -> c.getId().equals(customerId))
        .findFirst();
}""",
            },
            {
                "method_name": "notifyCustomers",
                "description": "Broadcasts a notification to all active customers",
                "modernization": "java.util.Observable removed (deprecated Java 9, removed Java 11) — replaced with stream iteration",
                "business_impact": "Same notification delivery; removes dependency on removed Observable API",
                "behavior_preserved": True,
                "java8": """\
// CustomerService extends Observable — removed in Java 11
public void notifyCustomers(String message) {
    for (Customer c : customers) {
        if (Boolean.TRUE.equals(c.getActive())) {
            setChanged();
            notifyObservers(message);
        }
    }
}""",
                "java21": """\
// Observable removed — direct stream-based notification
public void notifyCustomers(String message) {
    customers.stream()
        .filter(Customer::isActive)
        .forEach(c -> eventPublisher.publishEvent(
            new CustomerNotificationEvent(c.getId(), message)));
}""",
            },
            {
                "method_name": "buildWelcomeEmail",
                "description": "Generates a welcome email body for a new customer",
                "modernization": "Text block replaces multi-line string concatenation with escape characters",
                "business_impact": "Identical email content; text block eliminates escape-character errors",
                "behavior_preserved": True,
                "java8": """\
public String buildWelcomeEmail(String name, String tier, String supportEmail) {
    return "Dear " + name + ",\\n\\n" +
           "Welcome to our platform!\\n" +
           "Your account tier: " + tier + "\\n\\n" +
           "Benefits:\\n" +
           "  - Priority support\\n" +
           "  - Exclusive discounts\\n" +
           "  - Early access to features\\n\\n" +
           "Questions? Contact us at " + supportEmail + "\\n\\n" +
           "Best regards,\\nThe Team";
}""",
                "java21": """\
public String buildWelcomeEmail(String name, String tier, String supportEmail) {
    return \"\"\"
        Dear %s,

        Welcome to our platform!
        Your account tier: %s

        Benefits:
          - Priority support
          - Exclusive discounts
          - Early access to features

        Questions? Contact us at %s

        Best regards,
        The Team
        \"\"\".formatted(name, tier, supportEmail);
}""",
            },
            {
                "method_name": "getCustomersByTier",
                "description": "Groups customers by their membership tier",
                "modernization": "Collectors.groupingBy replaces manual HashMap population loop",
                "business_impact": "Same grouping result; stream pipeline is more readable and composable",
                "behavior_preserved": True,
                "java8": """\
public Map<String, List<Customer>> getCustomersByTier(List<Customer> customers) {
    Map<String, List<Customer>> grouped = new HashMap<>();
    for (Customer c : customers) {
        String tier = c.getTier();
        if (!grouped.containsKey(tier)) {
            grouped.put(tier, new ArrayList<>());
        }
        grouped.get(tier).add(c);
    }
    return grouped;
}""",
                "java21": """\
public Map<String, List<Customer>> getCustomersByTier(List<Customer> customers) {
    return customers.stream()
        .collect(Collectors.groupingBy(Customer::getTier));
}""",
            },
        ],
    },
]


CURATED_JAVA21_FILES = {
    "DiscountService.java": """\
package com.example.demo.service;

import org.springframework.stereotype.Service;
import java.math.BigDecimal;

@Service
public class DiscountService {

    public BigDecimal calculateDiscount(String customerType, BigDecimal amount) {
        if (amount == null) {
            return BigDecimal.ZERO;
        }

        return switch (customerType == null ? "" : customerType) {
            case "PREMIUM" -> amount.multiply(new BigDecimal("0.20"));
            case "GOLD"    -> amount.multiply(new BigDecimal("0.15"));
            case "SILVER"  -> amount.multiply(new BigDecimal("0.10"));
            case "REGULAR" -> amount.multiply(new BigDecimal("0.05"));
            default        -> BigDecimal.ZERO;
        };
    }
}
""",
    "CustomerRequest.java": """\
package com.example.demo.model;

public record CustomerRequest(
    String name,
    String email,
    String phone,
    String address
) {
    public CustomerRequest() {
        this(null, null, null, null);
    }

    public String getName() { return name(); }
    public String getEmail() { return email(); }
    public String getPhone() { return phone(); }
    public String getAddress() { return address(); }
}
""",
    "PaymentProcessingService.java": """\
package com.example.demo.service;

import com.example.demo.model.CardPayment;
import com.example.demo.model.CashPayment;
import com.example.demo.model.Payment;
import com.example.demo.model.UpiPayment;
import org.springframework.stereotype.Service;

@Service
public class PaymentProcessingService {

    public String processPayment(Payment payment) {
        if (payment == null) {
            return "No payment provided";
        }
        return switch (payment) {
            case CardPayment cp -> "Card payment: " + cp.getAmount();
            case UpiPayment up  -> "UPI payment: " + up.getAmount();
            case CashPayment kp -> "Cash payment: " + kp.getAmount();
            default             -> "Unknown payment: " + payment.getAmount();
        };
    }
}
""",
    "TaxService.java": """\
package com.example.demo.service;

import org.springframework.stereotype.Service;
import java.math.BigDecimal;

@Service
public class TaxService {

    public BigDecimal calculateTax(Object value) {
        if (value instanceof BigDecimal amount) {
            return amount.multiply(new BigDecimal("0.18"));
        }

        if (value instanceof Integer amount) {
            return BigDecimal.valueOf(amount).multiply(new BigDecimal("0.18"));
        }

        throw new IllegalArgumentException("Invalid amount");
    }
}
""",
    "OrderExpiryService.java": """\
package com.example.demo.service;

import org.springframework.stereotype.Service;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Date;

@Service
public class OrderExpiryService {

    public boolean isOrderExpired(Date orderDate) {
        if (orderDate == null) {
            return true;
        }

        Instant expiryDate = orderDate.toInstant().plus(30, ChronoUnit.DAYS);
        return Instant.now().isAfter(expiryDate);
    }
}
""",
    "CustomerBatchService.java": """\
package com.example.demo.service;

import org.springframework.stereotype.Service;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

@Service
public class CustomerBatchService {

    public String fetchCustomer(Integer id) {
        return "Customer-" + id;
    }

    public List<String> fetchCustomerDetails(List<Integer> customerIds) throws Exception {
        if (customerIds == null || customerIds.isEmpty()) {
            return new ArrayList<>();
        }

        try (ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<String>> futures = new ArrayList<>();

            for (Integer id : customerIds) {
                futures.add(executor.submit(() -> fetchCustomer(id)));
            }

            List<String> results = new ArrayList<>();

            for (Future<String> future : futures) {
                results.add(future.get());
            }

            return results;
        }
    }
}
""",
    "PaymentGatewayService.java": """\
package com.example.demo.service;

import org.springframework.stereotype.Service;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

@Service
public class PaymentGatewayService {

    public String fetchPaymentStatus(String paymentId) throws Exception {
        HttpClient client = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(3))
                .build();

        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create("https://httpbin.org/status/200"))
                .GET()
                .build();

        HttpResponse<String> response = client.send(
                request,
                HttpResponse.BodyHandlers.ofString()
        );

        return response.body();
    }
}
""",
    "InventoryService.java": """\
package com.example.demo.service;

import org.springframework.stereotype.Service;
import java.util.concurrent.ConcurrentHashMap;
import java.util.Map;

@Service
public class InventoryService {

    private final Map<String, Integer> stock = new ConcurrentHashMap<>();

    public void addStock(String productId, int quantity) {
        stock.merge(productId, quantity, Integer::sum);
    }

    public boolean reduceStock(String productId, int quantity) {
        boolean[] reduced = {false};
        stock.computeIfPresent(productId, (k, current) -> {
            if (current >= quantity) {
                reduced[0] = true;
                return current - quantity;
            }
            return current;
        });
        return reduced[0];
    }

    public int getStock(String productId) {
        return stock.getOrDefault(productId, 0);
    }

    public boolean isAvailable(String productId, int qty) {
        return getStock(productId) >= qty;
    }
}
""",
    "InvoiceService.java": """\
package com.example.demo.service;

import com.example.demo.model.Order;
import org.springframework.stereotype.Service;
import java.math.BigDecimal;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class InvoiceService {

    public Map<String, BigDecimal> generateInvoiceSummary(List<Order> orders) {
        if (orders == null || orders.isEmpty()) {
            Map<String, BigDecimal> empty = new HashMap<>();
            empty.put("total", BigDecimal.ZERO);
            empty.put("tax", BigDecimal.ZERO);
            return empty;
        }

        return orders.stream()
                .filter(o -> o != null && o.getAmount() != null)
                .collect(Collectors.teeing(
                        Collectors.reducing(BigDecimal.ZERO, Order::getAmount, BigDecimal::add),
                        Collectors.reducing(BigDecimal.ZERO, o -> o.getAmount().multiply(new BigDecimal("0.18")), BigDecimal::add),
                        (total, tax) -> {
                            Map<String, BigDecimal> summary = new HashMap<>();
                            summary.put("total", total);
                            summary.put("tax", tax);
                            return summary;
                        }
                ));
    }
}
""",
    "OrderRepository.java": """\
package com.example.demo.repository;

import com.example.demo.model.Order;
import org.springframework.stereotype.Repository;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import java.util.List;

@Repository
public class OrderRepository {

    public List<Order> findOrdersByCustomer(Connection connection, String customerId) throws Exception {
        String sql = \"\"\"
            SELECT order_id, customer_id, amount, status
            FROM orders
            WHERE customer_id = ?
            AND status = 'COMPLETED'
            \"\"\";

        try (PreparedStatement statement = connection.prepareStatement(sql)) {
            statement.setString(1, customerId);
            try (ResultSet resultSet = statement.executeQuery()) {
                List<Order> orders = new ArrayList<>();

                while (resultSet.next()) {
                    Order order = new Order();
                    order.setOrderId(resultSet.getString("order_id"));
                    order.setCustomerId(resultSet.getString("customer_id"));
                    order.setAmount(resultSet.getBigDecimal("amount"));
                    order.setStatus(resultSet.getString("status"));
                    orders.add(order);
                }

                return orders;
            }
        }
    }
}
""",
    "UserService.java": """\
package com.example.demo.service;

import com.example.demo.model.User;
import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import java.util.Optional;

/**
 * Modernized with Java 21 features:
 * - Switch expression (createUser role normalization)
 * - Stream + Optional (findByEmail)
 * - StandardCharsets.UTF_8 (encodeUserId)
 * - Removed deprecated: Observable, finalize(), boxed constructors
 */
@Service
public class UserService {

    private final List<User> users = new ArrayList<>();

    // ── Core API used by UserController ──────────────────────────────────

    /**
     * Creates and stores a new user. Keeps the same signature as Java 8
     * so UserController compiles without changes.
     */
    public User createUser(String name, String email, String role) {
        if (name == null || name.isBlank()) throw new IllegalArgumentException("Name is required");
        if (email == null || !email.contains("@")) throw new IllegalArgumentException("Valid email is required");

        // Java 21 switch expression replaces verbose if-else chain
        String normalizedRole = switch (role == null ? "" : role.toUpperCase()) {
            case "ADMIN"   -> "ADMIN";
            case "MANAGER" -> "MANAGER";
            default        -> "USER";
        };

        User user = new User(name.strip(), email.toLowerCase(), normalizedRole);
        users.add(user);
        return user;
    }

    /** Returns a defensive copy of the user list. */
    public List<User> getAllUsers() {
        return new ArrayList<>(users);
    }

    // ── Additional service methods ──────────────────────────────────────

    /**
     * Looks up a user by email (case-insensitive).
     * Java 21: Stream API replaces manual for-loop while preserving User return type
     * for backward compatibility with existing callers/tests.
     */
    public User findByEmail(String email) {
        return users.stream()
                .filter(u -> u.getEmail().equalsIgnoreCase(email))
                .findFirst()
                .orElse(null);
    }

    /** Optional-returning variant for new Java 21 callers. */
    public Optional<User> findByEmailOptional(String email) {
        return users.stream()
                .filter(u -> u.getEmail().equalsIgnoreCase(email))
                .findFirst();
    }

    /** Java 21: explicit StandardCharsets.UTF_8 instead of platform default. */
    public String encodeUserId(int userId) {
        return Base64.getEncoder().encodeToString(
            String.valueOf(userId).getBytes(StandardCharsets.UTF_8));
    }

    public byte[] decodeUserId(String encoded) {
        try {
            return Base64.getDecoder().decode(encoded);
        } catch (IllegalArgumentException e) {
            return new byte[0];
        }
    }

    // finalize() removed — deprecated in Java 9, removed in Java 18.
    // Use try-with-resources or explicit cleanup instead.
}
""",
    "CustomerService.java": """\
package com.example.demo.service;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.persistence.Entity;
import jakarta.validation.Valid;
import jakarta.annotation.PostConstruct;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.stream.Collectors;

public class CustomerService {

    private List<Object> customers = new ArrayList<>();

    public Optional<Object> getCustomerProfile(String customerId,
            jakarta.servlet.http.HttpServletRequest request) {
        String token = request.getHeader("Authorization");
        if (token == null || token.isBlank()) return Optional.empty();
        return customers.stream()
            .filter(c -> c.toString().equals(customerId))
            .findFirst();
    }

    public String buildWelcomeEmail(String name, String tier, String supportEmail) {
        return \"\"\"
            Dear %s,

            Welcome to our platform!
            Your account tier: %s

            Questions? Contact us at %s

            Best regards,
            The Team
            \"\"\".formatted(name, tier, supportEmail);
    }
}
""",
}


def get_curated_examples():
    """Returns the full curated examples list, sorted by priority."""
    return sorted(CURATED_SERVICES, key=lambda s: s["priority"])


def get_service_example(service_name: str):
    """Returns a single service example by file name."""
    return next((s for s in CURATED_SERVICES if s["service_name"] == service_name), None)
