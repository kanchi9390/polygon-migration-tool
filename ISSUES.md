# Issues Analysis

## Summary

| Type           | Critical | High | Medium | Low | Total |
| -------------- | -------- | ---- | ------ | --- | ----- |
| Product Issues | 0        | 1    | 2      | 0   | 3     |
| Code Issues    | 0        | 2    | 1      | 0   | 3     |

---

## Product Issues

### [P1] After update, the page still shows Easy

**Severity**: High

**Location**: `problems/views.py` around line 154, and the difficulty dropdown in `problems/templates/problems/index.html`

**Description**:  
I have checked this on problem `633995`. I changed Easy to Hard and clicked "Create/Update problem in Database". The page showed updated successfully. The database row was `hard`. The dropdown on that same page still showed Easy. I clicked Fetch Problem again, then it showed Hard.

**Impact**:

- The page said success, but I was still seeing Easy.

**Suggested Fix**:  
The dropdown should show the difficulty I just saved.

**Priority rationale**:  
I kept this first. The page said success and still showed Easy. The wrong id only shows a bad message.

![Success banner while the dropdown still shows Easy](screenshots/p1-dropdown-still-easy.png)

![Database row for 633995 is hard](screenshots/p1-difficulty-hard-in-db.png)

---

### [P2] Wrong id says the migration was rolled back

**Severity**: Medium

**Location**: `problems/views.py` around line 553

**Description**:  
I typed `999999` and clicked Fetch Problem. The page showed "Migration failed and all changes have been rolled back. Reason: HTTP Request Error: 400 Client Error: Bad Request for url: https://polygon.codeforces.com/api/problem.info". I did not click any migrate button. Nothing was saved.

**Impact**:

- I only fetched a wrong id, but the banner said the migration was rolled back.
- It showed the raw Polygon URL. It did not say this id was not found.

**Suggested Fix**:  
The banner should say the problem id was not found.

**Priority rationale**:  
I kept this above the `<p>` tags. The banner said rolled back. The tags are only hard to read.

![Fetch 999999 says the migration was rolled back](screenshots/p2-bad-id-rollback.png)

---

### [P3] Statement shows `<p>` tags and `$$$`

**Severity**: Medium

**Location**: `problems/views.py` around line 63, and the legend, input, output, and notes in `problems/templates/problems/index.html` (about lines 207, 215, 223, and 231)

**Description**:  
I fetched `633995`. Legend, input, output, and notes showed `<p>` tags and math like `$$$a$$$`. The regex only removes an empty `<p></p>` at the start. The rest came on the page as text.

**Impact**:

- I had to read tags and dollar signs, not a normal statement.

**Suggested Fix**:  
Show normal text, not the `<p>` tags and `$$$`.

**Priority rationale**:  
I kept this last. I can still read the statement. The first two are wrong about the save.

![Legend, input, output, and notes showing raw tags](screenshots/raw-markup.png)

---

## Code Issues

### [C1] Fetch, save, and storage are all inside `index`

**Severity**: High

**Location**: `index` in `problems/views.py`, from line 89 to the end of the file

**Description**:  
I have checked `index` in `problems/views.py`. It starts at line 89 and goes to the end of the file. Fetch, create or update, test description, and storage upload are all in this one function. One `try` covers all of them.

**Impact**:

- If I change one button, I have to edit the whole function.

**Suggested Fix**:  
Fetch, save, test description, and storage should be separate functions. Each one needs its own error.

**Priority rationale**:  
I kept this first. All the buttons use this one function.

---

### [C2] `PolygonAPI` is doing many jobs

**Severity**: High

**Location**: `PolygonAPI` in `problems/polygon_api.py`

**Description**:  
I have checked `PolygonAPI` in `problems/polygon_api.py`. The same class makes `apiSig`, calls Polygon, downloads the package, reads and writes Redis, compiles the checker, and uploads the files to MinIO. My fetch was slow. Redis code is in this class, but fetch did not read it. The storage upload is in this class too.

**Impact**:

- If I change the upload, I also have to change the Polygon calls.

**Suggested Fix**:  
Keep the Polygon calls here. Move Redis and the file upload out.

**Priority rationale**:  
I kept this above the slow fetch. This one class is doing too many things. The slow fetch still got the right tests.

---

### [C3] Fetch calls Polygon again even when the tests are in Redis

**Severity**: Medium

**Location**: `problems/views.py` around lines 253–257, and `get_all_test_cases` in `problems/polygon_api.py`

**Description**:  
I have checked this on problem `633995`. Fetch called `get_all_test_cases` and asked Polygon for every test, one input and one output at a time, then saved them in Redis for 30 minutes. I fetched the same problem again and it still called Polygon. First time took about 38 seconds. Next time took about 11 seconds. The migrate buttons read Redis. Fetch does not.

**Impact**:

- I had to wait on Polygon again even though the tests were already in Redis.

**Suggested Fix**:  
On fetch, read Redis first. Call Polygon only when the tests are not there.

**Priority rationale**:  
I kept this last. The fetch was slow, but I still got the right tests. The first two are about the code sitting in one place.

---

## Edge Case Analysis

### Q1

> A Polygon problem has 0 sample test cases but 15 regular test cases. What happens when you migrate this problem?

The problem saved as id 3 with no sample (test cases) rows. All 15 rows in `problems_problemtestcase` had `is_sample = f`. It didn't show any warning while adding the problem test cases.

![Problem 3 test rows, all is_sample false](screenshots/problem-b-test-rows.png) 

---

### Q2

> A problem is migrated with 20 test cases. Later, the problem setter removes 8 test cases on Polygon (now 12 remain). The problem is re-migrated. What happens?

I have checked on this scenario - Problem `633995` had 13 tests. I deleted 2 on Polygon and migrated again.  

The storage bucket has correct count of objects (22 objects - 11 testcases). `problems_problemtestcase`  database still have 13 entries. Rows 12 & 13 are not removed.

![Rows 12 and 13 still stored after tests were deleted on Polygon](screenshots/c2-stale-rows.png)

---

### Q3

> Two different Polygon problems have the exact same title: "Two Sum". You migrate the first one successfully. Then you try to migrate the second one. What happens?

The page showed a duplicate-slug error for `sum-of-two-numbers` But Database id 2 was used. After rename ,the problem saved as id 3 , slug `sum-of-two-numbers-b` . The storage bucket path is test_cases/3/

![Duplicate slug error for Sum of Two Numbers](screenshots/p3-duplicate-slug.png)

---

### Q4

> When test cases are saved to the database via "Migrate Test Description to Database", some data is intentionally discarded. What data is lost? Why might this cause problems?

 "Migrate Test Description to Database" cuts test data before it saves.  
The input and output are cut to 260 characters.  
Test 15 was 306 bytes in test_cases/3/15 storage and 260 characters in the database.

![Database length of test 15 is 260](screenshots/c3-db-length-260.png)

![Storage file 15 is 306 bytes](screenshots/c3-bucket-306.png)
