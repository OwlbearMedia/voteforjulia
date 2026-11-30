// The volunteer form is closed: the API ships with `VOLUNTEER_FORM_OPEN` unset,
// so `/send-email` refuses every submission with a 410. This pins what a real
// visitor sees -- the API's own message, not the generic fallback -- and that
// nothing reaches the mail or the sheet. When the form reopens, restore the
// success-path test from git history (it asserted the thank-you message and the
// new Sheets row).
const CLOSED_MESSAGE =
  'The volunteer form is closed. Thank you for your support! ' +
  'Please email info@voteforjulia.com to get in touch.';

describe('Volunteer form', () => {
  it('tells the visitor the form is closed', () => {
    cy.intercept('POST', '**/send-email').as('submit');

    cy.visit('/volunteer');

    cy.get('#contact-first-name').type('Cypress');
    cy.get('#contact-last-name').type('AutoTest');
    cy.get('#contact-email').type(`cypress-test+${Date.now()}@example.com`);
    cy.get('#contact-phone').type('5551234567');
    cy.get('#help-canvassing').check();
    cy.get('#contact-message').type('Automated Cypress test — safe to delete.');

    cy.get('button[type="submit"]').click();

    cy.wait('@submit').its('response.statusCode').should('equal', 410);
    cy.contains(CLOSED_MESSAGE).should('be.visible');
  });
});
