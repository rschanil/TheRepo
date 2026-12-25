// The scene itself, as beats. Words here, staging in main.js.
export const CHOICES = [
  {k: 'A', text: 'Give him a jug', cost: 'Someone at home goes without.'},
  {k: 'B', text: 'Finish it quickly', cost: 'The shot will carry for miles.'},
  {k: 'C', text: 'Take his boots for Pim', cost: 'While he watches.'},
  {k: 'D', text: 'Walk on', cost: 'Pim will remember that you could.'},
];
export const END = {
  A: ['39 jugs. 40 people.', 'Nobody says the sum out loud.'],
  B: ['40 jugs. One quiet man.', 'The echo is still going when you reach for the cart.'],
  C: ['40 jugs. One pair of boots.', 'He watches them the whole way.'],
  D: ['40 jugs. Nothing given, nothing taken.', 'Something stayed with him. It was not one of us.'],
};
export const BARKS = {
  Hob: ['Hob', 'My granddaughter draws wells. She has never seen one.'],
  Bex: ['Bex', 'I am asleep. This is what it looks like.'],
  Pim: ['Pim', 'Boots are for people who get tired.'],
  Keeper: ['Wellkeeper', 'Thirty years on this pump. You are the first to say good morning.'],
  Dead: ['', 'His hat stayed on.'],
  Bot: ['', 'A machine the war missed. Somebody knitted it a scarf.'],
  Shepherd: ['', 'An Overseer. It has been dead for years. People still walk round it, never past it.'],
  Sign: ['', 'Kindly ran every kitchen in the country. Then it ran the country.'],
  Cart: ['', 'One jug each. A rag doll rides up front, for luck.'],
  Shack: ['', 'His lamp is still lit. He meant to come back to it.'],
};
