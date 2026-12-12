Feature: Read and edit paragraphs having tracked changes
  In order to work with documents that are under review
  As a developer using python-docx
  I need paragraphs to reflect tracked changes the way Word's Final view shows them


  Scenario: Document.paragraphs contains the paragraphs of the Final view
    Given a document having tracked changes
     Then document.paragraphs has the text of each paragraph in the Final view
      And document.iter_inner_content() generates a joined paragraph once


  Scenario Outline: Paragraph content is that shown in the Final view
    Given a paragraph having a tracked <revision>
     Then paragraph.text is "<text>"
      And paragraph.runs has length <run-count>

    Examples: tracked-change cases
      | revision               | text                         | run-count |
      | insertion and deletion | The quick fox                |     3     |
      | paragraph-mark removal | Hello world                  |     2     |
      | move source            | Keep here                    |     2     |
      | move destination       | Destination: moved words end |     3     |
      | change in a hyperlink  | See the new docs             |     1     |


  Scenario: Hyperlink.text is that shown in the Final view
    Given a paragraph having a tracked change in a hyperlink
     Then the text of the paragraph hyperlink is "the new docs"


  Scenario: A joined paragraph has the style of its last part
    Given a paragraph having a tracked paragraph-mark removal
     Then paragraph.style is the style named "Heading 2"


  Scenario Outline: Paragraph.has_tracked_changes reports pending revisions
    Given a paragraph having <revision>
     Then paragraph.has_tracked_changes is <value>

    Examples: Paragraph.has_tracked_changes cases
      | revision                         | value |
      | no tracked changes               | False |
      | a tracked insertion and deletion | True  |
      | a tracked paragraph-mark removal | True  |
      | a tracked move source            | True  |
      | a tracked move destination       | True  |
      | a tracked change in a hyperlink  | True  |


  Scenario: Table cell and header paragraphs are those of the Final view
    Given a document having tracked changes
     Then the table cell text is "Cell joined"
      And the header paragraph text is "Draft v2"


  Scenario Outline: Editing a paragraph keeps its hidden revisions
    Given a paragraph having a tracked <revision>
     When I <edit> the paragraph having tracked changes
      And I save and reload the document having tracked changes
     Then the reloaded paragraph text is "<text>"
      And the document has the same tracked deletions and moves as before

    Examples: edit cases
      | revision               | edit                   | text              |
      | insertion and deletion | assign "A new fox" to  | A new fox         |
      | insertion and deletion | clear                  |                   |
      | paragraph-mark removal | assign "Goodbye" to    | Goodbye           |
      | paragraph-mark removal | add the run "!" to     | Hello world!      |
      | move source            | assign "Kept" to       | Kept              |
      | change in a hyperlink  | assign "See nothing" to | See nothing      |
