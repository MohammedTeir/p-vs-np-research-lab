if(NOT DEFINED PNP_CPP OR NOT DEFINED CASE OR NOT DEFINED WORK_DIR)
    message(FATAL_ERROR "PNP_CPP, CASE, and WORK_DIR are required")
endif()

set(EXPECTED_OUTPUT "")
if(CASE STREQUAL "multiline_clause")
    set(INPUT "p cnf 2 2\n1 2\n0\n-1 0\n")
    set(EXPECTED_EXIT 10)
    set(EXPECTED_OUTPUT "s SATISFIABLE")
elseif(CASE STREQUAL "same_line_clauses")
    set(INPUT "p cnf 1 2\n1 0 -1 0\n")
    set(EXPECTED_EXIT 20)
    set(EXPECTED_OUTPUT "s UNSATISFIABLE")
elseif(CASE STREQUAL "empty_clause")
    set(INPUT "p cnf 1 1\n0\n")
    set(EXPECTED_EXIT 20)
    set(EXPECTED_OUTPUT "s UNSATISFIABLE")
elseif(CASE STREQUAL "bad_header")
    set(INPUT "p cnf 1 nope\n1 0\n")
    set(EXPECTED_EXIT 1)
    set(EXPECTED_OUTPUT "Error:")
elseif(CASE STREQUAL "clause_count_mismatch")
    set(INPUT "p cnf 1 2\n1 0\n")
    set(EXPECTED_EXIT 1)
    set(EXPECTED_OUTPUT "Error:")
elseif(CASE STREQUAL "out_of_range_literal")
    set(INPUT "p cnf 1 1\n2 0\n")
    set(EXPECTED_EXIT 1)
    set(EXPECTED_OUTPUT "Error:")
elseif(CASE STREQUAL "unterminated_clause")
    set(INPUT "p cnf 1 1\n1\n")
    set(EXPECTED_EXIT 1)
    set(EXPECTED_OUTPUT "Error:")
else()
    message(FATAL_ERROR "Unknown DIMACS test case: ${CASE}")
endif()

set(INPUT_FILE "${WORK_DIR}/dimacs_${CASE}.cnf")
file(WRITE "${INPUT_FILE}" "${INPUT}")
execute_process(
    COMMAND "${PNP_CPP}" solve --in "${INPUT_FILE}"
    RESULT_VARIABLE ACTUAL_EXIT
    OUTPUT_VARIABLE ACTUAL_OUTPUT
    ERROR_VARIABLE ACTUAL_ERROR
)
if(NOT "${ACTUAL_EXIT}" STREQUAL "${EXPECTED_EXIT}")
    message(FATAL_ERROR
        "Case ${CASE}: expected exit ${EXPECTED_EXIT}, got ${ACTUAL_EXIT}.\n"
        "stdout: ${ACTUAL_OUTPUT}\nstderr: ${ACTUAL_ERROR}")
endif()
if(NOT "${ACTUAL_OUTPUT}${ACTUAL_ERROR}" MATCHES "${EXPECTED_OUTPUT}")
    message(FATAL_ERROR
        "Case ${CASE}: expected output matching '${EXPECTED_OUTPUT}'.\n"
        "stdout: ${ACTUAL_OUTPUT}\nstderr: ${ACTUAL_ERROR}")
endif()
message(STATUS "DIMACS CLI case passed: ${CASE}")
