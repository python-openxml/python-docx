Feature: Find the styles a document uses and remove the others
  In order to keep the styles of a document or template tidy
  As a developer using python-docx
  I need to know which styles are in use and a way to remove those that are not


  Scenario: Document.used_styles contains the styles in use
    Given a document having used and unused custom styles
     Then document.used_styles contains the styles applied in the document
      And document.used_styles contains the styles those styles depend on
      And document.used_styles does not contain the unused styles
      And document.used_styles is in the order of document.styles


  Scenario Outline: A header, footer or comment knows the styles it uses
    Given a document having used and unused custom styles
     Then the used_styles of the <story> contains <style-name>
      And the used_styles of the <story> does not contain Body Para

    Examples: story cases
      | story   | style-name   |
      | header  | Header Para  |
      | footer  | Page Label   |
      | comment | Comment Para |


  Scenario: Document.remove_unused_styles() removes the unused custom styles
    Given a document having used and unused custom styles
     When I call document.remove_unused_styles()
     Then the names of the unused custom styles are returned
      And the unused custom styles are not in the styles collection
      And the styles in use are still in the styles collection
      And the unused built-in styles are still in the styles collection
      And calling document.remove_unused_styles() again returns an empty list
