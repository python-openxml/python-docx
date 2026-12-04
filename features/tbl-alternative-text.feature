Feature: Read and write table alternative text
  In order to provide accessible descriptions of tables
  As a developer using python-docx
  I need to read and write table titles and descriptions

  Scenario Outline: Round-trip table alternative text
    Given a 2 x 2 table
     When I set the table alternative-text <property> to Original
      And I set the table alternative-text <property> to <value>
      And I save and reload the table alternative-text document
     Then the table alternative-text <property> is <value>

    Examples:
      | property    | value               |
      | title       | Sales & costs       |
      | description | Quarterly totals    |
      | title       | empty               |
      | description | empty               |
      | title       | None                |
      | description | None                |

  Scenario Outline: Unspecified alternative text
    Given a 2 x 2 table
     When I save and reload the table alternative-text document
     Then the table alternative-text <property> is None

    Examples:
      | property    |
      | title       |
      | description |
